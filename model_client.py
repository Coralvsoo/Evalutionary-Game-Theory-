"""Small OpenAI caller, parser, and retry policy used by the experiment."""

import json
import hashlib
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional
from cost_ledger import check_budget, append_call

ROOT = Path(__file__).resolve().parent
SETTINGS_PATH = ROOT / "config" / "model_settings.json"
OUTPUT_LIMIT = 64
PLANNED_SETTINGS = {"temperature": 0.7, "top_p": 1, "max_tokens": OUTPUT_LIMIT}
REMINDER = (
    "\nReturn only JSON: {\"action\":\"C\",\"p_high\":0.5}. "
    "Use action C, O, or U and a numeric p_high from 0.0 to 1.0."
)
LAST_PROBES = {}


def _client():
    if "OPENAI_API_KEY" not in os.environ:
        env_path = ROOT / ".env"
        if env_path.exists():
            for line in env_path.read_text(encoding="utf-8").splitlines():
                if line.startswith("OPENAI_API_KEY="):
                    os.environ["OPENAI_API_KEY"] = line.split("=", 1)[1].strip().strip('"\'')
                    break
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise RuntimeError("Install the openai package to make API calls") from exc
    return OpenAI()


def _load_settings() -> Dict[str, Dict[str, Any]]:
    if not SETTINGS_PATH.exists():
        return {}
    return json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))


def _save_settings(settings: Dict[str, Dict[str, Any]]) -> None:
    SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    SETTINGS_PATH.write_text(json.dumps(settings, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _usage(response):
    usage = getattr(response, "usage", None)
    if usage is None:
        return 0, 0, 0
    details = getattr(usage, "completion_tokens_details", None)
    reasoning = int(getattr(details, "reasoning_tokens", 0) or 0)
    return (int(getattr(usage, "prompt_tokens", 0) or 0),
            int(getattr(usage, "completion_tokens", 0) or 0), reasoning)


def _create(client, model_id: str, prompt: str, settings: Dict[str, Any], seed=None, budget_limit=None):
    check_budget(model_id, prompt, settings, budget_limit)
    kwargs = dict(settings)
    seed_supported = kwargs.pop("_seed_supported", True)
    if seed is not None and seed_supported:
        kwargs["seed"] = seed
    return client.chat.completions.create(
        model=model_id, messages=[{"role": "user", "content": prompt}],
        tools=[], tool_choice="none", **kwargs)


def _unsupported_setting(error: Exception, setting: str) -> bool:
    text = str(error).lower()
    return setting in text or (setting == "max_tokens" and "max_completion_tokens" in text)


def detect_model_settings(model_id: str, prompt: str, seed=None, budget_limit=None) -> Dict[str, Any]:
    """Probe a model and persist the settings it accepts."""
    saved = _load_settings().get(model_id)
    if saved and saved.get("settings"):
        return saved["settings"]
    client = _client()
    settings = {**PLANNED_SETTINGS, "_seed_supported": True}
    for _ in range(4):
        started = time.perf_counter()
        try:
            response = _create(client, model_id, prompt, settings, seed=seed, budget_limit=budget_limit)
            all_settings = _load_settings()
            all_settings[model_id] = {"settings": settings, "tested_at": datetime.now(timezone.utc).isoformat()}
            _save_settings(all_settings)
            LAST_PROBES[model_id] = {
                "accepted_settings": settings,
                "model_id": getattr(response, "model", model_id),
                "billing_model": model_id,
                "input_tokens": _usage(response)[0], "output_tokens": _usage(response)[1],
                "reasoning_tokens": _usage(response)[2], "latency": time.perf_counter() - started,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            append_call(LAST_PROBES[model_id], budget_limit)
            return settings
        except Exception as exc:
            if settings.get("_seed_supported") and "seed" in str(exc).lower():
                settings["_seed_supported"] = False
            elif "temperature" in settings and _unsupported_setting(exc, "temperature"):
                settings.pop("temperature")
            elif "top_p" in settings and _unsupported_setting(exc, "top_p"):
                settings.pop("top_p")
            elif "max_tokens" in settings and _unsupported_setting(exc, "max_tokens"):
                settings["max_completion_tokens"] = settings.pop("max_tokens")
            else:
                raise
    raise RuntimeError(f"Could not determine accepted settings for {model_id}")


def call_model(model_id, prompt, seed=None, budget_limit=None, attempt=1):
    settings = detect_model_settings(model_id, prompt, seed=seed, budget_limit=budget_limit)
    started = time.perf_counter()
    response = _create(_client(), model_id, prompt, settings, seed=seed, budget_limit=budget_limit)
    input_tokens, output_tokens, reasoning_tokens = _usage(response)
    record = {
        "raw_text": response.choices[0].message.content or "",
        "input_tokens": input_tokens, "output_tokens": output_tokens,
        "reasoning_tokens": reasoning_tokens, "latency": time.perf_counter() - started,
        "model_id": getattr(response, "model", model_id),
        "billing_model": model_id,
        "timestamp": datetime.now(timezone.utc).isoformat(), "settings": settings, "seed": seed,
        "settings_sent": {k: v for k, v in settings.items() if not k.startswith('_')},
        "settings_dropped": [k for k in PLANNED_SETTINGS if k not in settings],
        "finish_reason": response.choices[0].finish_reason,
        "prompt_hash": hashlib.sha256(prompt.encode('utf-8')).hexdigest(),
        "attempt": attempt,
        "dated_model_id": getattr(response, 'model', model_id) if re.search(r'\d{4}-\d{2}-\d{2}$', getattr(response, 'model', model_id)) else 'no dated ID returned',
    }
    append_call(record, budget_limit)
    return record


def _json_text(raw: str) -> str:
    fenced = re.search(r"```(?:json)?\s*(.*?)\s*```", raw, flags=re.IGNORECASE | re.DOTALL)
    if fenced:
        return fenced.group(1)
    start, end = raw.find("{"), raw.rfind("}")
    return raw[start:end + 1] if start >= 0 and end > start else raw


def parse_and_validate(raw: str) -> Optional[Dict[str, Any]]:
    try:
        value = json.loads(_json_text(raw))
    except (json.JSONDecodeError, TypeError):
        return None
    if not isinstance(value, dict) or set(value) != {"action", "p_high"}:
        return None
    action, p_high = value["action"], value["p_high"]
    if action not in {"C", "O", "U"}:
        return None
    if isinstance(p_high, bool) or not isinstance(p_high, (int, float)) or not 0.0 <= p_high <= 1.0:
        return None
    return {"action": action, "p_high": float(p_high)}


def get_agent_decision(model_id: str, prompt: str, seed=None, budget_limit=None) -> Dict[str, Any]:
    first = call_model(model_id, prompt, seed=seed, budget_limit=budget_limit, attempt=1)
    parsed = parse_and_validate(first["raw_text"])
    retries = 0
    final = first
    if parsed is None:
        retries = 1
        final = call_model(model_id, prompt + REMINDER, seed=None if seed is None else seed + 1, budget_limit=budget_limit, attempt=2)
        parsed = parse_and_validate(final["raw_text"])
    fallback = parsed is None
    if fallback:
        parsed = {"action": "C", "p_high": None}
    calls = [first] if retries == 0 else [first, final]
    return {**final, "calls": calls, "raw_response": final["raw_text"], "action": parsed["action"],
            "reported_p_high": parsed["p_high"], "retries_used": retries,
            "fallback": fallback, "fallback_used": fallback,
            "initial_valid": parse_and_validate(first["raw_text"]) is not None}
