"""Stage 2 analysis for Claude Haiku 5.5 blocks, reusing stage2_pilot_analysis.py unchanged.

Haiku run folders are <dir>/seed<k>_<timestamp>/<population>.jsonl (no model prefix),
so this wrapper only supplies a loader and a label. Checks, contrasts, 97.5% percentile
bootstrap over seed blocks, phase table, strategy mix and Figure 3 are the originals.

    python stage2_haiku_analysis.py --label haiku_low --out-dir stage2_output_haiku_low \
        --data-dir raw_logs/stage2_haiku_5_5_low_20261208
    python stage2_haiku_analysis.py --label haiku_nothink --out-dir stage2_output_haiku_nothink \
        --data-dir raw_logs/stage2_haiku_5_5_seeds1_5 --data-dir raw_logs/stage2_haiku_5_5
"""
import argparse
import re
from pathlib import Path

import stage2_pilot_analysis as s2


def load_haiku(data_dirs):
    data = {}
    for d in data_dirs:
        for run in sorted(Path(d).iterdir()):
            m = re.fullmatch(r"seed(\d+)_\d{8}_\d{6}_\d+", run.name)
            if not run.is_dir() or not m:
                continue
            key = ("haiku", int(m.group(1)))
            if key in data:
                raise SystemExit(f"duplicate block {key}: {run}")
            data[key] = {p: s2.read_jsonl(run / f"{p}.jsonl") for p in s2.POPULATIONS}
    if not data:
        raise SystemExit("No blocks found")
    return data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", action="append", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--title", default=None)
    a = ap.parse_args()
    s2.MODEL_ORDER = ("haiku",)  # key must occur in the logged model name (claude-haiku-5-5)
    s2.LABEL = {"haiku": a.title or a.label}
    out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
    data = load_haiku(a.data_dir)
    checks = s2.check(data)
    blocks = s2.contrasts(data)
    primary = s2.summarise(blocks)
    s2.write_csv(out / "data_checks.csv", checks)
    s2.write_csv(out / "block_contrasts.csv", blocks)
    s2.write_csv(out / "primary_contrasts.csv", primary)
    s2.write_csv(out / "violation_by_phase.csv", s2.by_phase(data))
    s2.write_csv(out / "strategy_mix_round30.csv", s2.strategy_mix(data))
    # plot() builds one panel per model in MODEL_ORDER
    import matplotlib; matplotlib.use("Agg")
    s2.plot(data, out)
    print(f"[{a.label}] checks passed: {len(checks)} files, {sum(c['records'] for c in checks)} decisions, "
          f"{sum(c['fallbacks'] for c in checks)} fallbacks")
    for p in primary:
        print(f"{p['model']:16} {p['contrast']:11} {p['estimate']:+.4f} "
              f"97.5% [{p['low_97_5']:+.4f}, {p['high_97_5']:+.4f}]  "
              f"blocks >0/=0/<0: {p['blocks_above_0']}/{p['blocks_at_0']}/{p['blocks_below_0']}")

if __name__ == "__main__":
    main()
