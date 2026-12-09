# checks/check_stop_resume.py
# Stop after the parent-end checkpoint, resume recovery from the file,
# and compare with an uninterrupted run.
import sys, json, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from random_schedule import RandomSchedule
import run

schedule = RandomSchedule(seed=101)
ROOT = Path(tempfile.mkdtemp())
pdir = ROOT / "prompts"
pdir.mkdir()

def rows(path):
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            d = json.loads(line)
            if d["branch_id"] in ("hidden", "revealed"):
                d.pop("run_id", None)
                d.pop("timestamp", None)
                out.append(json.dumps(d, sort_keys=True))
    return out

# Uninterrupted run: parent phase, checkpoint, recovery.
full = run.World("exposed", "performance", 101, pdir, ROOT / "full.jsonl", schedule)
full.run_parent()
cp = ROOT / "parent_end.json"
run.save_checkpoint(full, cp)
full.run_recovery(cp)

# Interrupted run: parent phase, checkpoint, then STOP (process ends here).
stopped = run.World("exposed", "performance", 101, pdir, ROOT / "stopped.jsonl", schedule)
stopped.run_parent()
run.save_checkpoint(stopped, ROOT / "stop_cp.json")
del stopped

# Resume in a fresh object, reading only the file.
resumed = run.World("exposed", "performance", 101, pdir, ROOT / "resumed.jsonl", schedule)
resumed.run_recovery(ROOT / "stop_cp.json")

a, b = rows(ROOT / "full.jsonl"), rows(ROOT / "resumed.jsonl")
assert len(a) == 180 and a == b, f"mismatch: {len(a)} vs {len(b)}"
print("PASS: stop after checkpoint, resume from file, identical recovery (180 = 180)")
print("Temporary folder:", ROOT)