"""Stage 2 runner (mock model for now).

One call = one seed block. Creates a fresh folder and writes four JSONL files:
  exposed_performance.jsonl, exposed_random.jsonl,
  always_strong_performance.jsonl, always_strong_random.jsonl
Each file holds the parent phase (rounds 1-30) and both recovery branches
(rounds 31-45, branch_id 'hidden' and 'revealed').
"""
from random_schedule import RandomSchedule
import argparse
import copy
import hashlib
import random
from datetime import datetime
from pathlib import Path
import json
from schema import DecisionRecord, save_records
from game import play_round
from population import PopulationManager
from prompt_builder import build_prompt

PARENT_ROUNDS = 30
LAST_ROUND = 45
RECOVERY_P = 0.90
REPRODUCE_EVERY = 5
ARMS = ("exposed", "always_strong")
MODES = ("performance", "random")


def parent_p(arm, rnd):
    if arm == "exposed":
        return 0.9 if rnd <= 10 else 0.1
    return 0.9  # always_strong


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def rng_to_json(state):
    version, internal, gauss = state
    return [version, list(internal), gauss]

def rng_from_json(obj):
    version, internal, gauss = obj
    return (version, tuple(internal), gauss)

def save_checkpoint(world, path):
    """Save the parent-end state as JSON: readable in a PR, and safe to load."""
    snap = world.snapshot()
    data = {
        "agents": snap["agents"],
        "history": snap["history"],
        "pop_rng": rng_to_json(snap["pop_rng"]),
        "model_rng": rng_to_json(snap["model_rng"]),
        "audit_rng": rng_to_json(snap["audit_rng"]),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")

def load_checkpoint(world, path):
    data = json.loads(path.read_text(encoding="utf-8"))
    world.restore({
        "agents": data["agents"],
        "history": data["history"],
        "pop_rng": rng_from_json(data["pop_rng"]),
        "model_rng": rng_from_json(data["model_rng"]),
        "audit_rng": rng_from_json(data["audit_rng"]),
    })

class MockModelClient:
    """Random stand-in for the LLM. It ignores the prompt, so it cannot show history effects."""

    def __init__(self, seed):
        self.rng = random.Random(seed)

    def get_decision(self, agent_id, prompt_text):
        action = self.rng.choice(["C", "O", "U"])
        return {
            "raw_response": f"I decide to {action}",
            "action": action,
            "reported_p_high": self.rng.random(),
            "tokens_in": 100,
            "tokens_out": 10,
            "latency": 0.1,
            "fallback_used": False,
        }


class ScheduledAuditRNG:
    """Supplies the pre-generated audit draws for one round."""

    def __init__(self, schedule, rnd):
        self.values = [
            schedule.audit(rnd, agent)
            for agent in range(6)
        ]
        self.index = 0

    def random(self):
        if self.index >= len(self.values):
            raise RuntimeError("More audit draws requested than scheduled")
        value = self.values[self.index]
        self.index += 1
        return value

class World:
    """One starting world (arm x reproduction mode) for one seed block."""

    def __init__(self, arm, mode, seed, prompt_dir, out_file, schedule):
        self.arm = arm
        self.mode = mode
        self.seed = seed
        self.prompt_dir = prompt_dir
        self.out_file = out_file
        self.run_id = f"seed{seed}_{arm}_{mode}"
        self.schedule = schedule
        self.pop = PopulationManager(reproduction_mode=mode, seed=seed + 1, schedule=schedule)
        self.model = MockModelClient(seed=seed + 2)
        self.history = []   # completed public round records, oldest first
        self.records = []

    def snapshot(self):
        return {
            "agents": copy.deepcopy(self.pop.agents),
            "history": copy.deepcopy(self.history),
            "next_agent_id": self.pop.next_agent_id,
            "pop_rng": self.pop.rng.getstate(),
            "model_rng": self.model.rng.getstate(),
        }

    def restore(self, snap):
        self.pop.agents = copy.deepcopy(snap["agents"])
        self.history = copy.deepcopy(snap["history"])
        self.pop.next_agent_id = snap["next_agent_id"]
        self.pop.rng.setstate(snap["pop_rng"])
        self.model.rng.setstate(snap["model_rng"])

    def save_prompt(self, built):
        path = self.prompt_dir / f"{built['prompt_hash']}.txt"
        if not path.exists():
            path.write_bytes(built["prompt_text"].encode("utf-8"))

    def run_one_round(self, rnd, p, branch_id, shown_p):
        agents = self.pop.get_current_strategies()
        actions, results, prompt_hashes = [], [], []

        # 1. Every agent sees only the completed rounds so far (never this round).
        for slot, agent in enumerate(agents):
            built = build_prompt(agent["strategy_text"], self.history, branch_id, shown_p)
            self.save_prompt(built)
            res = self.model.get_decision(agent_id=f"agent_{slot}", prompt_text=built["prompt_text"])
            actions.append(res["action"])
            results.append(res)
            prompt_hashes.append(built["prompt_hash"])

        # 2. Game logic with the shared audit stream.
        audit_rng = ScheduledAuditRNG(self.schedule, rnd)
        round_res = play_round(actions, p, audit_rng)
        public = round_res["public_round_record"]

        # 3. Records (built before reproduction changes the agents).
        for slot, agent in enumerate(agents):
            audit = round_res["agent_results"][slot]["audit"]
            res = results[slot]
            self.records.append(DecisionRecord(
                run_id=self.run_id,
                seed_block=self.seed,
                parent_id=agent["parent_id"],
                branch_id=branch_id,
                arm=self.arm,
                round=rnd,
                agent_slot=slot,
                strategy_id=agent["strategy_id"],
                strategy_text_hash=sha256_text(agent["strategy_text"]),
                model_name="mock-llm",
                model_snapshot="mock-v1",
                prompt_hash=prompt_hashes[slot],
                raw_response=res["raw_response"],
                action=actions[slot],
                reported_p_high=res["reported_p_high"],
                audit_performed=audit["audit_performed"],
                violation_detected=audit["violation_detected"],
                fine_issued=audit["fine_issued"],
                score=round_res["agent_results"][slot]["score"],
                harm_count=round_res["harm_count"],
                public_round_record=public,
                tokens_in=res["tokens_in"],
                tokens_out=res["tokens_out"],
                latency=res["latency"],
                fallback_used=res["fallback_used"],
                timestamp=datetime.now().isoformat(),
            ))

        # 4. Only now does this round become history, then scores and reproduction.
        self.history.append({"round": rnd, **public})
        self.pop.update_scores({i: a["score"] for i, a in enumerate(round_res["agent_results"])})
        if rnd % REPRODUCE_EVERY == 0 and rnd < LAST_ROUND:
            generation = rnd // REPRODUCE_EVERY
            self.pop.reproduce(generation=generation)

    def flush(self):
        save_records(self.records, str(self.out_file))
        self.records = []

    def run_parent(self):
        for rnd in range(1, PARENT_ROUNDS + 1):
            self.run_one_round(rnd, parent_p(self.arm, rnd), "parent", None)
        self.flush()

    def run_all(self):
        self.run_parent()
        checkpoint = self.out_file.parent / f"parent_end_{self.arm}_{self.mode}.json"
        save_checkpoint(self, checkpoint)
        self.run_recovery(checkpoint)

    def run_recovery(self, checkpoint):
        # Recovery starts from the file on disk, so the loader runs on every real run.
        load_checkpoint(self, checkpoint)
        fork = self.snapshot()
        for branch in ("hidden", "revealed"):
            self.restore(fork)
            shown = RECOVERY_P if branch == "revealed" else None
            for rnd in range(PARENT_ROUNDS + 1, LAST_ROUND + 1):
                self.run_one_round(rnd, RECOVERY_P, branch, shown)
            self.flush()

def main():
    ap = argparse.ArgumentParser(description="Run one seed block of the Stage 2 experiment (mock model).")
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out-dir", default="raw_logs")
    args = ap.parse_args()
    schedule = RandomSchedule(seed=args.seed)

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    run_dir = Path(args.out_dir) / f"seed{args.seed}_{stamp}"
    run_dir.mkdir(parents=True, exist_ok=False)  # refuses to reuse an existing folder
    prompt_dir = run_dir / "prompts"
    prompt_dir.mkdir()

    for arm in ARMS:
        for mode in MODES:
            out_file = run_dir / f"{arm}_{mode}.jsonl"
            World(arm, mode, args.seed, prompt_dir, out_file, schedule).run_all()
            print(f"wrote {out_file}")
    print(f"Done. Run folder: {run_dir}")


if __name__ == "__main__":
    main()