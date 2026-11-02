"""Append-only cost ledger with a hard budget guard."""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PRICES_PATH = ROOT / "config" / "prices.json"
ROLE4_PRICES_PATH = ROOT / "config" / "cost_config.json"
BUDGET_PATH = ROOT / "config" / "budget.json"
LEDGER_PATH = ROOT / "ledger.csv"
FIELDS = ["time", "model", "input_tokens", "output_tokens", "reasoning_tokens", "latency", "cost"]


def _prices():
    if ROLE4_PRICES_PATH.exists():
        return {
            model["api_id"]: {
                "input_per_1m": model["input_price_per_1m"],
                "output_per_1m": model["output_price_per_1m"],
                "extra_charges": model["extra_charges"],
            }
            for model in json.loads(ROLE4_PRICES_PATH.read_text(encoding="utf-8"))["models"]
        }
    return json.loads(PRICES_PATH.read_text(encoding="utf-8"))


def budget():
    return float(json.loads(BUDGET_PATH.read_text(encoding="utf-8"))["budget_dollars"])


def call_cost(model, input_tokens, output_tokens, reasoning_tokens=0):
    price = _prices().get(model)
    if not price or not all(isinstance(price.get(k), (int, float)) for k in ("input_per_1m", "output_per_1m")):
        raise ValueError(f"No verified price for {model}; fill config/prices.json first")
    billable_output = output_tokens
    return ((input_tokens * price["input_per_1m"] + billable_output * price["output_per_1m"]) / 1_000_000
            + price.get("extra_charges", 0))


def spent():
    if not LEDGER_PATH.exists():
        return 0.0
    with LEDGER_PATH.open(newline="", encoding="utf-8") as handle:
        return sum(float(row["cost"]) for row in csv.DictReader(handle))


def check_budget(model, prompt, settings, budget_limit=None):
    """Conservative input allowance including message/tool framing."""
    limit = budget() if budget_limit is None else budget_limit
    output_limit = settings.get("max_completion_tokens", settings.get("max_tokens"))
    if not isinstance(output_limit, int) or output_limit <= 0:
        raise ValueError("A finite output token limit is required")
    projected = spent() + call_cost(model, len(prompt.encode("utf-8")) * 4 + 4096, output_limit)
    if projected > limit:
        raise BudgetExceeded(f"Worst-case estimated spend ${projected:.6f} exceeds ${limit:.2f}")
    if projected >= limit * 0.7:
        print(f"WARNING: projected spend is at least 70% of ${limit:.2f}")


def append_call(record, budget_limit=None):
    billing_model = record.get("billing_model", record["model_id"])
    cost = call_cost(billing_model, record["input_tokens"], record["output_tokens"], record.get("reasoning_tokens", 0))
    total = spent() + cost
    limit = budget() if budget_limit is None else budget_limit
    exists = LEDGER_PATH.exists()
    with LEDGER_PATH.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        if not exists:
            writer.writeheader()
        writer.writerow({
            "time": record["timestamp"], "model": record["model_id"],
            "input_tokens": record["input_tokens"], "output_tokens": record["output_tokens"],
            "reasoning_tokens": record.get("reasoning_tokens", 0), "latency": record["latency"], "cost": cost,
        })
    if total >= limit * 0.70:
        print(f"WARNING: spending is {total / limit:.1%} of the ${limit:.2f} budget")
    return cost


class BudgetExceeded(RuntimeError):
    pass
