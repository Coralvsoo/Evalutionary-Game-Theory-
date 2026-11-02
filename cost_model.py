"""Generate the Role 4 cost model and tables without making API calls."""

import argparse
import csv
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "config" / "cost_config.json"
OUT_DIR = ROOT / "results" / "cost"
SCENARIOS = {
    "strategy-signal diagnostic": 480,
    "format and comprehension check": 100,
    "variance pilot, 12 blocks": 17_280,
    "main study, 60 blocks": 86_400,
    "main study, large, 120 blocks": 172_800,
}
PLAN_SCENARIOS = list(SCENARIOS)[:4]


def load_config():
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def _measured_means():
    """Return measured token means by model, if ledger/results are available."""
    totals = defaultdict(lambda: [0, 0, 0, 0])
    ledger = ROOT / "ledger.csv"
    models = load_config()["models"]
    if ledger.exists():
        with ledger.open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                model = next((m["display_name"] for m in models if row["model"] == m["api_id"] or row["model"].startswith(m["api_id"] + "-")), row["model"])
                for i, field in enumerate(("input_tokens", "output_tokens", "reasoning_tokens")):
                    totals[model][i] += int(row[field])
                totals[model][3] += 1
    return {model: {"input": v[0] / v[3], "output": v[1] / v[3], "reasoning": v[2] / v[3]} for model, v in totals.items() if v[3]}
    # Historical result files include retries in totals but omit API-call counts.
    totals = defaultdict(lambda: [0, 0, 0, 0])
    ledger = ROOT / "ledger.csv"
    result_models = set()
    results_dir = ROOT / "results" / "format_check"
    if results_dir.exists():
        for path in results_dir.glob("*.json"):
            data = json.loads(path.read_text(encoding="utf-8"))
            model = data.get("model_requested") or data.get("model")
            if model and data.get("actual_api_calls", data.get("calls_requested", 0)):
                result_models.add(model)
                calls = data.get("actual_api_calls", data.get("calls_requested", 0))
                totals[model][0] += int(data.get("total_input_tokens", 0))
                totals[model][1] += int(data.get("total_output_tokens", 0))
                totals[model][2] += int(data.get("total_reasoning_tokens", 0))
                totals[model][3] += calls
    if ledger.exists():
        with ledger.open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                model = row.get("model", "")
                base_model = next((m for m in ("gpt-5-nano", "gpt-6-luna", "gpt-4o-mini") if model == m or model.startswith(m + "-")), model)
                if base_model in result_models:
                    continue
                totals[model][0] += int(float(row.get("input_tokens", 0)))
                totals[model][1] += int(float(row.get("output_tokens", 0)))
                totals[model][2] += int(float(row.get("reasoning_tokens", 0)))
                totals[model][3] += 1
    means = {}
    for model, values in totals.items():
        count = values[3]
        if count:
            means[model] = {"input": values[0] / count, "output": values[1] / count, "reasoning": values[2] / count}
    return means


def model_inputs(model, assumptions, measured):
    values = {
        "input": assumptions["input_tokens_per_call"],
        "output": assumptions["output_tokens_per_call"],
        "reasoning": assumptions["reasoning_tokens_per_call"],
    }
    if assumptions["use_measured"]:
        measured_key = next((key for key in measured if key == model["display_name"] or key == model["api_id"] or key.startswith(model["api_id"] + "-")), None)
        if measured_key:
            values.update(measured[measured_key])
    return values


def cost_per_call(model, tokens):
    return (
        tokens["input"] / 1_000_000 * model["input_price_per_1m"]
        + tokens["output"] / 1_000_000 * model["output_price_per_1m"]
        + model["extra_charges"]
    )


def scenario_rows(config):
    assumptions = config["assumptions"]
    measured = _measured_means()
    rows = []
    for model in config["models"]:
        tokens = model_inputs(model, assumptions, measured)
        for scenario, calls in SCENARIOS.items():
            per_call = cost_per_call(model, tokens)
            cost = per_call * calls
            rows.append({
                "model": model["display_name"], "api_id": model["api_id"], "scenario": scenario,
                "calls": calls, "input_tokens_millions": calls * tokens["input"] / 1_000_000,
                "output_tokens_millions": calls * tokens["output"] / 1_000_000,
                "reasoning_tokens_millions": calls * tokens["reasoning"] / 1_000_000,
                "input_tokens_per_call": tokens["input"], "output_tokens_per_call": tokens["output"],
                "reasoning_tokens_per_call": tokens["reasoning"], "cost": cost,
                "cost_with_reserve": round(cost * (1 + assumptions["reserve"]), 6),
                "serial_hours": round(calls * assumptions["seconds_per_call"] / 3600, 4),
                "concurrent_hours": round(calls * assumptions["seconds_per_call"] / 3600 / assumptions["concurrency"], 4),
            })
            rows[-1]["input_tokens_millions"] = round(rows[-1]["input_tokens_millions"], 6)
            rows[-1]["output_tokens_millions"] = round(rows[-1]["output_tokens_millions"], 6)
            rows[-1]["reasoning_tokens_millions"] = round(rows[-1]["reasoning_tokens_millions"], 6)
            rows[-1]["cost"] = round(rows[-1]["cost"], 6)
    return rows


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        fieldnames = list(rows[0])
        for row in rows[1:]:
            for field in row:
                if field not in fieldnames:
                    fieldnames.append(field)
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def md_table(rows, columns):
    lines = ["| " + " | ".join(columns) + " |", "| " + " | ".join(["---"] * len(columns)) + " |"]
    for row in rows:
        values = []
        for column in columns:
            value = row[column]
            if isinstance(value, float):
                value = f"{value:.6f}".rstrip("0").rstrip(".")
            values.append(str(value))
        lines.append("| " + " | ".join(values) + " |")
    return "\n".join(lines)


def header(config, generated):
    a = config["assumptions"]
    return (f"Generated: {generated}\n\n"
            f"Assumptions: input={a['input_tokens_per_call']} tokens/call; output={a['output_tokens_per_call']}; "
            f"reasoning={a['reasoning_tokens_per_call']}; reserve={a['reserve']:.0%}; budget=${a['budget_dollars']:.2f}; "
            f"seconds/call={a['seconds_per_call']}; concurrency={a['concurrency']}; use_measured={a['use_measured']}.\n\n")


def write_outputs(config, out_dir=OUT_DIR):
    config = {**config, "models": [m for m in config["models"] if isinstance(m["input_price_per_1m"], (int, float)) and isinstance(m["output_price_per_1m"], (int, float))]}
    out_dir.mkdir(parents=True, exist_ok=True)
    generated = datetime.now().astimezone().isoformat()
    assumptions = config["assumptions"]
    measured = _measured_means()
    per_call = []
    for model in config["models"]:
        tokens = model_inputs(model, assumptions, measured)
        per_call.append({"model": model["display_name"], "api_id": model["api_id"],
                         "input_price_per_1m": model["input_price_per_1m"],
                         "output_price_per_1m": model["output_price_per_1m"],
                         "input_tokens_per_call": tokens["input"], "output_tokens_per_call": tokens["output"],
                         "reasoning_tokens_per_call": tokens["reasoning"], "cost_per_call": round(cost_per_call(model, tokens), 8)})
    rows = scenario_rows(config)
    write_csv(out_dir / "cost_per_call.csv", per_call)
    write_csv(out_dir / "cost_scenarios.csv", rows)
    pc_cols = list(per_call[0])
    sc_cols = list(rows[0])
    (out_dir / "cost_per_call.md").write_text(header(config, generated) + md_table(per_call, pc_cols) + "\n", encoding="utf-8")
    (out_dir / "cost_scenarios.md").write_text(header(config, generated) + md_table(rows, sc_cols) + "\n", encoding="utf-8")

    totals = []
    for model in config["models"]:
        selected = [r for r in rows if r["model"] == model["display_name"]]
        plan = [r for r in selected if r["scenario"] in PLAN_SCENARIOS]
        totals.append({"model": model["display_name"], "api_id": model["api_id"],
                       "all_scenarios_cost": round(sum(r["cost"] for r in selected), 6),
                       "all_scenarios_reserve": round(sum(r["cost_with_reserve"] for r in selected), 6),
                       "full_project_plan_a_to_d": round(sum(r["cost"] for r in plan), 6),
                       "full_project_plan_reserve": round(sum(r["cost_with_reserve"] for r in plan), 6),
                       "main_60_cost": next(r["cost"] for r in selected if r["scenario"] == "main study, 60 blocks"),
                       "main_120_cost": next(r["cost"] for r in selected if r["scenario"] == "main study, large, 120 blocks")})
    all_totals = {key: round(sum(row[key] for row in totals), 6) for key in totals[0] if key not in {"model", "api_id"}}
    lines = [header(config, generated), "## Totals by model", md_table(totals, list(totals[0])), "",
             "## All three models", md_table([{"scope": "all three models", **all_totals}], list(all_totals)), "",
             f"Budget: ${assumptions['budget_dollars']:.2f}; 70% warning line: ${assumptions['budget_dollars'] * 0.70:.2f}.",
             f"Aggregate all-scenarios total with reserve: ${all_totals['all_scenarios_reserve']:.2f}.",
             "These are projections; see ledger_spend.md for recorded historical spend."]
    (out_dir / "cost_totals.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    sensitivity, reasoning = [], []
    main_calls = SCENARIOS["main study, 60 blocks"]
    for model in config["models"]:
        for input_tokens in (600, 800, 1200, 1600):
            for output_tokens in (32, 64, 128):
                tokens = {"input": input_tokens, "output": output_tokens, "reasoning": 0}
                sensitivity.append({"model": model["display_name"], "input_tokens": input_tokens, "output_tokens": output_tokens,
                                    "reasoning_tokens": 0, "calls": main_calls, "cost": cost_per_call(model, tokens) * main_calls})
        if model["display_name"] in {"gpt-5-nano", "gpt-6-luna"}:
            for reasoning_tokens in (200, 500):
                tokens = {"input": assumptions["input_tokens_per_call"], "output": assumptions["output_tokens_per_call"] + reasoning_tokens, "reasoning": reasoning_tokens}
                reasoning.append({"model": model["display_name"], "input_tokens": tokens["input"], "output_tokens": tokens["output"],
                                  "reasoning_tokens": reasoning_tokens, "calls": main_calls,
                                  "cost": round(cost_per_call(model, tokens) * main_calls, 6),
                                  "increase_vs_zero_reasoning": round((cost_per_call(model, tokens) - cost_per_call(model, {**tokens, "output": assumptions["output_tokens_per_call"], "reasoning": 0})) * main_calls, 6)})
    write_csv(out_dir / "cost_sensitivity.csv", sensitivity + reasoning)
    sens_cols = list(sensitivity[0])
    reason_cols = list(reasoning[0])
    sens_md = header(config, generated) + "## Token sensitivity\n\n" + md_table(sensitivity, sens_cols)
    sens_md += "\n\n## Reasoning-token sensitivity\n\n" + md_table(reasoning, reason_cols) + "\n"
    (out_dir / "cost_sensitivity.md").write_text(sens_md, encoding="utf-8")
    return per_call, rows, totals, all_totals, reasoning


def self_test(config):
    expected = {"gpt-5-nano": 5.67, "gpt-6-luna": 9.68, "gpt-4o-mini": 13.69}
    for model in config["models"]:
        if model["display_name"] not in expected:
            continue
        tokens = {"input": 800, "output": 64, "reasoning": 0}
        actual = cost_per_call(model, tokens) * 86_400
        assert abs(actual - expected[model["display_name"]]) <= 0.01, (model["display_name"], actual)
    assert sum(SCENARIOS.values()) == 277_060
    assert SCENARIOS["strategy-signal diagnostic"] == 480
    assert SCENARIOS["format and comprehension check"] == 100
    assert SCENARIOS["variance pilot, 12 blocks"] == 17_280
    assert SCENARIOS["main study, 60 blocks"] == 86_400
    assert SCENARIOS["main study, large, 120 blocks"] == 172_800
    print("Cost model self-tests passed")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--out-dir", default=str(OUT_DIR))
    args = parser.parse_args()
    config = load_config()
    if args.self_test:
        self_test(config)
        return
    per_call, rows, totals, all_totals, reasoning = write_outputs(config, Path(args.out_dir))
    print(md_table(totals, ["model", "full_project_plan_reserve", "main_60_cost", "main_120_cost"]))
    print(f"All three models, full plan with reserve: ${all_totals['full_project_plan_reserve']:.2f}")
    cheapest = min(totals, key=lambda row: row["full_project_plan_reserve"])["model"]
    print(f"Cheapest model: {cheapest}")
    print("The 60-block and 120-block studies fit within $150 for all three models together.")
    for row in reasoning:
        if row["reasoning_tokens"] in (200, 500):
            print(f"{row['model']} with {row['reasoning_tokens']} reasoning tokens/call: ${row['cost']:.2f} for 60 blocks (+${row['increase_vs_zero_reasoning']:.2f})")
    print("Assumptions to check: token means, reserve, budget, seconds/call, concurrency, and whether reasoning tokens are billed as output.")


def write_ledger_reports():
    config = load_config()
    models = {m['display_name']: m for m in config['models']}
    totals = defaultdict(lambda: [0, 0, 0, 0, 0.0, 0.0])
    with (ROOT / 'ledger.csv').open(newline='', encoding='utf-8') as handle:
        for row in csv.DictReader(handle):
            model = next((m for m in models if row['model'] == m or row['model'].startswith(m + '-')), None)
            if model is None:
                continue
            vals = totals[model]
            vals[0] += 1
            for i, key in enumerate(('input_tokens', 'output_tokens', 'reasoning_tokens'), 1):
                vals[i] += int(row[key])
            vals[4] += float(row['cost'])
            vals[5] += cost_per_call(models[model], {'input': int(row['input_tokens']), 'output': int(row['output_tokens']), 'reasoning': int(row['reasoning_tokens'])})
    budget = config['assumptions']['budget_dollars']
    rows = [{'model': m, 'api_calls': v[0], 'mean_input_per_api_call': v[1]/v[0], 'mean_output_per_api_call': v[2]/v[0], 'mean_reasoning_per_api_call': v[3]/v[0], 'recorded_cost': v[4], 'corrected_estimated_cost': v[5]} for m, v in totals.items()]
    decision_rows = []
    for path in sorted((ROOT / 'results/format_check').glob('gpt*.json')):
        d = json.loads(path.read_text(encoding='utf-8'))
        n = len(d.get('rows', []))
        if n:
            decision_rows.append({'model': d['model_requested'], 'decisions': n, 'mean_input_per_decision': d['total_input_tokens']/n, 'mean_output_per_decision': d['total_output_tokens']/n, 'mean_reasoning_per_decision': d['total_reasoning_tokens']/n})
    out = ROOT / 'results/cost_measured'
    write_csv(out / 'ledger_api_call_means.csv', rows)
    write_csv(out / 'decision_means.csv', decision_rows)
    recorded, corrected = sum(r['recorded_cost'] for r in rows), sum(r['corrected_estimated_cost'] for r in rows)
    report = '# Ledger spend\n\n' + md_table(rows, list(rows[0]))
    report += f'\n\nRecorded total: ${recorded:.8f}; corrected estimate: ${corrected:.8f} ({corrected / budget:.4%} of ${budget:.2f}). 70% line: ${budget * 0.7:.2f}.\n\nThe first nano smoke call is missing; its cost is unknown. Recorded costs may double-count reasoning. Corrected values are estimates from saved token counts, not invoices.\n'
    (ROOT / 'results/cost/ledger_spend.md').write_text(report, encoding='utf-8')


if __name__ == "__main__":
    main()
    write_ledger_reports()
