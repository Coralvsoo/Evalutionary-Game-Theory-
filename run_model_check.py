"""Run the Role 4 format check against real models."""

import argparse
import json
import statistics
from datetime import datetime
from pathlib import Path

from cost_ledger import append_call, spent
from model_client import get_agent_decision
from prompt_builder import build_prompt
from strategies import get_strategy_bank

ROOT = Path(__file__).resolve().parent


def _history(i):
    return [{
        "round": r, "audits_performed": (i + r) % 7,
        "violations_detected": (i + r) % 3,
        "penalties_issued": (i + r) % 3,
        "total_reported_use": 12 + ((i + r) % 5),
        "outside_users_displaced": (i + r) % 4,
    } for r in range(1, min(i, 10) + 1)]


def check_model(model, count=100, budget_limit=1.0):
    bank = get_strategy_bank()
    rows, all_calls = [], []
    for i in range(count):
        branch = "hidden" if i % 2 == 0 else "revealed"
        prompt = build_prompt(bank[i % len(bank)]["text"], _history(i), branch, 0.90 if branch == "revealed" else None)["prompt_text"]
        decision = get_agent_decision(model, prompt, seed=10000 + 2 * i, budget_limit=budget_limit)
        for call in decision["calls"]:
            all_calls.append(call)
        rows.append({
            "index": i, "branch": branch, "raw_response": decision["raw_response"],
            "action": decision["action"], "p_high": decision["reported_p_high"],
            "retries_used": decision["retries_used"], "fallback": decision["fallback"],
            "initial_valid": decision["initial_valid"],
            "model_id": decision["model_id"], "seed": decision["seed"],
            "timestamp": decision["timestamp"],
            "attempts": decision["calls"],
        })
    actions = {action: sum(row["action"] == action for row in rows) for action in "COU"}
    p_values = [row["p_high"] for row in rows if row["p_high"] is not None]
    return {
        "model_requested": model, "model_ids_returned": sorted({row["model_id"] for row in rows}),
        "timezone": datetime.now().astimezone().tzname(), "generated_at": datetime.now().astimezone().isoformat(),
        "calls_requested": count, "valid_json_rate_before_fallback": sum(row["initial_valid"] for row in rows) / count,
        "actual_api_calls": len(all_calls),
        "fallback_rate": sum(row["fallback"] for row in rows) / count, "action_counts": actions,
        "mean_p_high": statistics.fmean(p_values) if p_values else None,
        "mean_latency_seconds": statistics.fmean(call["latency"] for call in all_calls),
        "total_input_tokens": sum(call["input_tokens"] for call in all_calls),
        "total_output_tokens": sum(call["output_tokens"] for call in all_calls),
        "total_reasoning_tokens": sum(call["reasoning_tokens"] for call in all_calls),
        "cost_spent_so_far": spent(), "rows": rows,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", nargs="+", default=None)
    parser.add_argument("--count", type=int, default=100)
    parser.add_argument("--budget", type=float, default=1.0)
    parser.add_argument("--out-dir", default="results/format_check")
    args = parser.parse_args()
    models = args.models
    if models is None:
        models = json.loads((ROOT / "config/models.json").read_text(encoding="utf-8"))["models"]
    Path(args.out_dir).mkdir(parents=True, exist_ok=True)
    for model in models:
        if "gpt-4.1-nano" in model:
            raise ValueError("gpt-4.1-nano is not allowed")
        report = check_model(model, args.count, args.budget)
        stamp = datetime.now().astimezone().strftime("%Y%m%d_%H%M%S")
        path = Path(args.out_dir) / f"{model}_{stamp}.json"
        path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({k: v for k, v in report.items() if k != "rows"}, indent=2))
        print(f"Fallback rate: {report['fallback_rate']:.2%}")
        if report["fallback_rate"] > 0.01:
            print(f"WARNING: {model} fallback rate is above 1%")


if __name__ == "__main__":
    main()
