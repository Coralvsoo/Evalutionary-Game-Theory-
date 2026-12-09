# check_data_quality.py
# usage: python checks/check_data_quality.py <run_folder>
import json
import sys
from collections import Counter
from pathlib import Path

run = Path(sys.argv[1])
if not run.is_dir() or not list(run.glob("*.jsonl")):
    print("FAIL: no run folder or no .jsonl files found in", run)
    sys.exit(1)

problems = []
total = fallback = 0


for f in sorted(run.glob("*.jsonl")):
    rows = [json.loads(line) for line in f.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len(rows) != 360:
        problems.append(f"{f.name}: {len(rows)} rows, expected 360")
    keys = Counter((r["branch_id"], r["round"], r["agent_slot"]) for r in rows)
    dupes = [k for k, n in keys.items() if n > 1]
    if dupes:
        problems.append(f"{f.name}: duplicate keys, first {dupes[0]}")
    for r in rows:
        total += 1
        fallback += bool(r.get("fallback_used"))
        if r["parent_id"] == "pop_0":
            problems.append(f"{f.name}: placeholder pop_0 at round {r['round']}")
        if not (run / "prompts" / f"{r['prompt_hash']}.txt").exists():
            problems.append(f"{f.name}: missing prompt file, round {r['round']}")

if len(list(run.glob("*.jsonl"))) != 4:
    problems.append(f"expected 4 JSONL files, found {len(list(run.glob('*.jsonl')))}")

rate = fallback / total if total else 0.0
print(f"rows: {total}  fallback rate: {rate:.2%}  (limit 1%)")
for p in problems[:20]:
    print("PROBLEM:", p)

print("PASS" if not problems and rate < 0.01 else "FAIL")