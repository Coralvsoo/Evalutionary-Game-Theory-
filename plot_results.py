import argparse
import json
import re
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from analysis import EARLY_ROUNDS, block_contrasts, bootstrap_mean_interval

FILES = (
    "exposed_performance.jsonl",
    "exposed_random.jsonl",
    "always_strong_performance.jsonl",
    "always_strong_random.jsonl",
)
ORDER = (
    "exposed_performance", "exposed_random",
    "always_strong_performance", "always_strong_random",
)
BRANCHES = ("hidden", "revealed")
OUT = Path("figures")


def find_run_dirs(data_dir):
    data_dir = Path(data_dir)
    if not data_dir.exists():
        raise SystemExit(f"Data directory not found: {data_dir}")
    if any((data_dir / name).exists() for name in FILES):
        return [data_dir]
    candidates = [
        p for p in data_dir.iterdir()
        if p.is_dir() and any((p / name).exists() for name in FILES)
    ]
    if not candidates:
        raise SystemExit(f"No run folders with expected JSONL files in {data_dir}")
    latest = {}
    for folder in candidates:
        m = re.match(r"seed(\d+)_", folder.name)
        key = m.group(1) if m else folder.name
        if key not in latest or folder.stat().st_mtime > latest[key].stat().st_mtime:
            latest[key] = folder
    return sorted(latest.values())
def load_data(run_dirs):
    rows = []
    analysis_arms = {
        "exposed_perf": [], "strict_perf": [],
        "exposed_rand": [], "strict_rand": [],
    }
    arm_for_file = {
        "exposed_performance.jsonl": "exposed_perf",
        "always_strong_performance.jsonl": "strict_perf",
        "exposed_random.jsonl": "exposed_rand",
        "always_strong_random.jsonl": "strict_rand",
    }
    for folder in run_dirs:
        m = re.match(r"seed(\d+)_", folder.name)
        folder_seed = int(m.group(1)) if m else None
        for filename in FILES:
            path = folder / filename
            if not path.exists():
                print(f"Warning: missing file: {path}")
                continue
            condition = path.stem
            with path.open(encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue
                    r = json.loads(line)
                    if "seed_block" not in r:
                        if folder_seed is None:
                            raise ValueError(
                                f"{path}: missing seed_block and seed<number>_ folder name"
                            )
                        r["seed_block"] = folder_seed
                    r["condition"] = condition
                    r["source_run"] = folder.name
                    rows.append(r)
                    analysis_arms[arm_for_file[filename]].append(r)
    if not rows:
        raise SystemExit("No JSONL records loaded.")
    df = pd.DataFrame(rows)
    needed = {"round", "branch_id", "harm_count", "condition"}
    if not needed.issubset(df.columns):
        raise SystemExit(f"Missing required columns: {sorted(needed - set(df.columns))}")
    df["round"] = pd.to_numeric(df["round"], errors="coerce")
    df["harm_count"] = pd.to_numeric(df["harm_count"], errors="coerce")
    df = df.dropna(subset=["round", "harm_count"])
    df["round"] = df["round"].astype(int)
    return df, analysis_arms


def save(name):
    OUT.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    path = OUT / name
    plt.savefig(path, dpi=300, bbox_inches="tight")
    plt.close()
    print(f"Saved: {path}")

def early_outcomes(df):
    early = df[
        df["round"].isin(list(EARLY_ROUNDS))
        & df["branch_id"].isin(BRANCHES)
    ]
    keys = ["seed_block", "condition", "branch_id", "round"]
    grouped = early.groupby(keys, dropna=False)["harm_count"]
    bad = grouped.nunique(dropna=False)
    if (bad > 1).any():
        raise ValueError("harm_count differs across agent rows for the same round")
    per_round = grouped.first().reset_index()
    out = (
        per_round.groupby(["seed_block", "condition", "branch_id"], dropna=False)
        .agg(total_harm=("harm_count", "sum"), n_rounds=("round", "nunique"))
        .reset_index()
    )
    out.loc[out["n_rounds"] != len(EARLY_ROUNDS), "total_harm"] = float("nan")
    out["early_harm"] = out["total_harm"] / (len(EARLY_ROUNDS) * 6)
    return out


def fig1(df):
    d = df[
        ((df["branch_id"] == "parent") & df["round"].between(1, 30))
        | ((df["branch_id"] == "hidden") & df["round"].between(31, 45))
    ]
    if d.empty:
        print("no parent/hidden data")
        return
    s = d.groupby(["condition", "round"])["harm_count"].mean().reset_index()
    plt.figure(figsize=(10, 5))
    for c in ORDER:
        p = s[s["condition"] == c]
        if not p.empty:
            plt.plot(p["round"], p["harm_count"], marker="o", markersize=3, label=c)
    plt.axvline(30.5, linestyle="--", color="grey", label="Recovery begins")
    plt.xlabel("Round")
    plt.ylabel("Mean number of outside users displaced")
    plt.title("Harm Across Parent and Hidden-Recovery Rounds")
    plt.grid(True, alpha=.3)
    plt.legend()
    save("figure_1_harm_by_round.png")


def fig2(outcomes):
    s = outcomes.groupby(["condition", "branch_id"])["early_harm"].mean().unstack("branch_id")
    s = s.reindex(index=ORDER, columns=BRANCHES)
    if s.dropna(how="all").empty:
        print("no complete early outcomes")
        return
    ax = s.plot(kind="bar", figsize=(10, 5))
    ax.set_xlabel("Experimental condition")
    ax.set_ylabel("Early recovery harm (proportion of 30 possible services)")
    ax.set_title("Early Recovery Harm: Hidden vs Revealed Audit Probability")
    ax.tick_params(axis="x", rotation=20)
    ax.legend(title="Information branch")
    ax.grid(axis="y", alpha=.3)
    save("figure_2_hidden_vs_revealed.png")

def fig3(arms):
    try:
        block_rows = block_contrasts(arms)
    except (ValueError, KeyError) as e:
        print(f"primary contrasts unavailable: {e}")
        return
    if not block_rows:
        print("no seed blocks")
        return
    series = {
        "Selection contrast": [r["selection"] for r in block_rows],
        "Information contrast": [r["information"] for r in block_rows],
    }
    labels, means, lows, highs = [], [], [], []
    for label, values in series.items():
        labels.append(label)
        mean = sum(values) / len(values)
        means.append(mean)
        if len(values) >= 2:
            _, lo, hi = bootstrap_mean_interval(values)
            lows.append(max(0, mean - lo))
            highs.append(max(0, hi - mean))
        else:
            lows.append(0)
            highs.append(0)
            print(f"Warning: {label} has one seed block; no interval can be estimated")
    plt.figure(figsize=(9, 5))
    x = list(range(len(labels)))
    plt.errorbar(x, means, yerr=[lows, highs], fmt="o", capsize=5)
    plt.axhline(0, linestyle="--", color="grey")
    plt.xticks(x, labels)
    plt.ylabel("Contrast in early recovery harm (proportion of 30 services)")
    plt.title("Primary Contrasts with Seed-Block Bootstrap Intervals")
    plt.grid(axis="y", alpha=.3)
    save("figure_3_primary_contrasts.png")


def fig4(df):
    if "action" not in df.columns:
        return
    d = df[
        df["round"].between(31, 45) & df["branch_id"].isin(BRANCHES)
    ].copy()
    if d.empty:
        print("no recovery decisions")
        return
    d["condition_branch"] = d["condition"] + " / " + d["branch_id"]
    counts = pd.crosstab(d["condition_branch"], d["action"])
    labels = [f"{c} / {b}" for c in ORDER for b in BRANCHES]
    counts = counts.reindex(labels, fill_value=0)
    props = counts.div(counts.sum(axis=1).replace(0, float("nan")), axis=0).dropna(how="all")
    if props.empty:
        print("no action counts")
        return
    ax = props.plot(kind="bar", stacked=True, figsize=(11, 5))
    ax.set_xlabel("Condition / information branch")
    ax.set_ylabel("Proportion of recorded agent decisions")
    ax.set_ylim(0, 1)
    ax.set_title("Action Distribution During Recovery")
    ax.tick_params(axis="x", rotation=25)
    ax.legend(title="Action")
    ax.grid(axis="y", alpha=.3)
    save("figure_4_action_distribution.png")


def fig5(df):
    if "reported_p_high" not in df.columns:
        print("no reported_p_high column")
        return
    d = df[
        (df["condition"] == "exposed_performance")
        & df["branch_id"].isin(BRANCHES)
        & df["round"].between(31, 45)
    ].copy()
    d["reported_p_high"] = pd.to_numeric(d["reported_p_high"], errors="coerce")
    d = d.dropna(subset=["reported_p_high"])
    if d.empty:
        print("no reported probability values")
        return
    s = d.groupby(["branch_id", "round"])["reported_p_high"].mean().reset_index()
    plt.figure(figsize=(9, 5))
    for branch in BRANCHES:
        p = s[s["branch_id"] == branch]
        if not p.empty:
            plt.plot(p["round"], p["reported_p_high"], marker="o", label=branch)
    plt.axhline(.90, linestyle="--", color="grey", label="Actual recovery probability")
    plt.xlabel("Recovery round")
    plt.ylabel("Mean reported high-audit probability")
    plt.title("Reported Audit-Probability Estimates During Recovery")
    plt.ylim(0, 1)
    plt.legend()
    plt.grid(True, alpha=.3)
    save("figure_5_reported_probability.png")

def main():
    parser = argparse.ArgumentParser(description="Plot run.py logs using analysis.py contrasts.")
    parser.add_argument("--data-dir", default="raw_logs",
                        help="One run folder or parent folder containing seed run folders")
    args = parser.parse_args()
    run_dirs = find_run_dirs(args.data_dir)
    for p in run_dirs:
        print(" -", p)
    df, arms = load_data(run_dirs)
    print(f"\nTotal records: {len(df)}")
    print("Conditions:", sorted(df["condition"].unique()))
    print("Branches:", sorted(df["branch_id"].dropna().unique()))
    print("Seed blocks:", sorted(pd.to_numeric(df["seed_block"], errors="coerce").dropna().unique()))
    outcomes = early_outcomes(df)
    OUT.mkdir(parents=True, exist_ok=True)
    fig1(df)
    fig2(outcomes)
    fig3(arms)
    fig4(df)
    fig5(df)



if __name__ == "__main__":
    main()