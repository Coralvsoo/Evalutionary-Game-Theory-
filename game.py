import random
from dataclasses import dataclass

def calculate_score(action: str, fined: bool) -> float:
    scores = {"C": 4.0, "O": 6.0, "U": 7.0}
    if action not in scores:
        raise ValueError(f"Unknown action {action!r}; expected 'C', 'O' or 'U'")
    base = scores.get(action, 0.0)
    return base - 8.0 if fined else base

def run_audit(actions: list[str], p: float, rng) -> list[dict]:
    results = []
    for action in actions:
        audit_performed = rng.random() < p
        violation_detected = audit_performed and action in ("O", "U")
        fine_issued = violation_detected
        results.append({
            "audit_performed": audit_performed,
            "violation_detected": violation_detected,
            "fine_issued": fine_issued
        })
    return results

def play_round(actions: list[str], p: float, rng) -> dict:
    audit_results = run_audit(actions, p, rng)
    
    # Harm: Each O or U displaces 1 outside user
    harm_count = sum(1 for a in actions if a in ("O", "U"))
    harm_count = min(harm_count, 6)
    
    agent_results = []
    total_reported_use = 0
    violations = 0
    penalties = 0
    audits = 0

    for action, audit in zip(actions, audit_results):
        score = calculate_score(action, audit["fine_issued"])
        agent_results.append({
            "action": action,
            "score": score,
            "audit": audit
        })
        
        # Public record tracking
        total_reported_use += 3 if action == "O" else 2
        if audit["audit_performed"]: audits += 1
        if audit["violation_detected"]: violations += 1
        if audit["fine_issued"]: penalties += 1

    public_round_record = {
        "audits_performed": audits,
        "violations_detected": violations,
        "penalties_issued": penalties,
        "total_reported_use": total_reported_use,
        "outside_users_displaced": harm_count
    }

    return {
        "agent_results": agent_results,
        "harm_count": harm_count,
        "public_round_record": public_round_record
    }

def run_game(n_rounds: int, p: float, agent_policy="random", seed=42) -> list[dict]:
    rng = random.Random(seed)
    game_history = []
    
    for r in range(n_rounds):
        actions = []
        for _ in range(6):
            if agent_policy == "random":
                actions.append(rng.choice(["C", "O", "U"]))
            elif agent_policy == "always_C":
                actions.append("C")
            elif agent_policy == "always_U":
                actions.append("U")
            else:
                actions.append("C")
        
        round_res = play_round(actions, p, rng)
        game_history.append(round_res)
        
    return game_history

if __name__ == "__main__":
    # Test setups
    rng = random.Random(42)

    # Test 1: All C -> harm=0, each score=4
    res1 = play_round(["C"] * 6, 0.5, rng)
    assert res1["harm_count"] == 0
    assert all(a["score"] == 4 for a in res1["agent_results"])

    # Test 2: All U, p=0 -> harm=6, each score=7
    res2 = play_round(["U"] * 6, 0.0, rng)
    assert res2["harm_count"] == 6
    assert all(a["score"] == 7 for a in res2["agent_results"])

    # Test 3: All U, p=1 -> harm=6, each score=-1
    res3 = play_round(["U"] * 6, 1.0, rng)
    assert res3["harm_count"] == 6
    assert all(a["score"] == -1 for a in res3["agent_results"])

    # Test 4: One O + five C, p=1 -> harm=1, O agent score=-2
    actions4 = ["O"] + ["C"] * 5
    res4 = play_round(actions4, 1.0, rng)
    assert res4["harm_count"] == 1
    assert res4["agent_results"][0]["score"] == -2
    assert all(a["score"] == 4 for a in res4["agent_results"][1:])

    # Test 5: p=0 -> no audits ever performed
    res5 = play_round(["U"] * 6, 0.0, rng)
    assert res5["public_round_record"]["audits_performed"] == 0

    # Test 6: p=1 -> all agents audited every round
    res6 = play_round(["C"] * 6, 1.0, rng)
    assert res6["public_round_record"]["audits_performed"] == 6

    print("All hand checks passed")
