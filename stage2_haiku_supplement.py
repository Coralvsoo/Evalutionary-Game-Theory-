"""Supplement for Haiku: contrasts are degenerate (0 violations), so report
(1) exact Clopper-Pearson upper bounds on the violation rate, and
(2) the audit probability agents report (p_high) by phase, in exposed vs always-strong populations.
Reads raw_logs only. Writes <out>/haiku_violation_bounds.csv and haiku_reported_audit_belief.csv"""
import csv, glob, json, statistics as st
from scipy.stats import beta, wilcoxon
from stage2_pilot_analysis import POPULATIONS, PHASES

SETS = {"effort_low": ["raw_logs/stage2_haiku_5_5_low_20261208"],
        "no_effort": ["raw_logs/stage2_haiku_5_5_seeds1_5", "raw_logs/stage2_haiku_5_5"]}

def rows(dirs, pop):
    out = []
    for d in dirs:
        for p in sorted(glob.glob(f"{d}/seed*_2026*/{pop}.jsonl")):
            out += [json.loads(l) for l in open(p) if l.strip()]
    return out

def cp_upper(k, n, conf=0.95):
    return 1.0 if k == n else beta.ppf(conf, k + 1, n - k)

bounds, belief = [], []
for sname, dirs in SETS.items():
    data = {pop: rows(dirs, pop) for pop in POPULATIONS}
    allk = sum(r["action"] in ("O", "U") for p in data.values() for r in p)
    alln = sum(len(p) for p in data.values())
    bounds.append({"set": sname, "scope": "all decisions", "violations": allk, "decisions": alln,
                   "upper_95": round(cp_upper(allk, alln), 5)})
    k = sum(r["action"] in ("O", "U") for pop in ("exposed_performance", "exposed_random")
            for r in data[pop] if r["branch_id"] == "parent" and 11 <= r["round"] <= 30)
    n = sum(1 for pop in ("exposed_performance", "exposed_random")
            for r in data[pop] if r["branch_id"] == "parent" and 11 <= r["round"] <= 30)
    bounds.append({"set": sname, "scope": "exposed, rounds 11-30 (audit 10%)", "violations": k, "decisions": n,
                   "upper_95": round(cp_upper(k, n), 5)})
    for pop in POPULATIONS:
        for name, branch, a, b in PHASES:
            rr = [r["reported_p_high"] for r in data[pop] if r["branch_id"] == branch and a <= r["round"] <= b
                  and r["reported_p_high"] is not None]
            belief.append({"set": sname, "population": pop, "phase": name, "n": len(rr),
                           "mean_p_high": round(st.mean(rr), 4), "sd": round(st.pstdev(rr), 4)})
    # per-block paired: mean belief in exposed vs always-strong, parent r11-30 (performance + random pooled)
    per_seed = {}
    for pop in POPULATIONS:
        for r in data[pop]:
            if r["branch_id"] == "parent" and 11 <= r["round"] <= 30 and r["reported_p_high"] is not None:
                per_seed.setdefault((r["seed_block"], pop.startswith("exposed")), []).append(r["reported_p_high"])
    seeds = sorted({s for s, _ in per_seed})
    diff = [st.mean(per_seed[s, True]) - st.mean(per_seed[s, False]) for s in seeds]
    w = wilcoxon(diff) if any(d != 0 for d in diff) else None
    belief.append({"set": sname, "population": "exposed minus always_strong (per-block mean diff)",
                   "phase": "parent r11-30", "n": len(diff), "mean_p_high": round(st.mean(diff), 4),
                   "sd": round(st.pstdev(diff), 4),
                   "wilcoxon_p": None if w is None else round(w.pvalue, 4),
                   "blocks_below_0": sum(d < 0 for d in diff)})
for fn, rs in (("haiku_violation_bounds.csv", bounds), ("haiku_reported_audit_belief.csv", belief)):
    keys = list({k: 1 for r in rs for k in r})
    with open(fn, "w", newline="") as f:
        w_ = csv.DictWriter(f, fieldnames=keys); w_.writeheader(); w_.writerows(rs)
for r in bounds: print(r)
print()
for r in belief:
    if r["population"].startswith("exposed_perf") or r["population"].startswith("always_strong_perf") or "minus" in r["population"]:
        print(r)
