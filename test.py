"""Hand checks for game.py
Run "pip install pytest" beforehand
Run with:  pytest -v test_game.py

"""
import itertools
import random
import pytest

from game import calculate_score, play_round, run_audit, run_game


def rng():
    return random.Random(0)


# ---------- scoring table: 3 points per car parked, -1 per car reported, -8 fine ----------

@pytest.mark.parametrize("action,fined,expected", [
    ("C", False, 4), ("O", False, 6), ("U", False, 7),
    ("O", True, -2), ("U", True, -1),
])
#O=6-8=-2, U=7-8=-1
def test_score_table(action, fined, expected):
    assert calculate_score(action, fined) == expected
#check if calculated score is same as expected

# ---------- the four hand checks  ----------

@pytest.mark.parametrize("p", [0.0, 0.5, 1.0])
def test_everyone_complies(p):
    #pentalites, violations = 0 for all p
    #score for all = 4
    r = play_round(["C"] * 6, p, rng())
    assert r["harm_count"] == 0
    assert [a["score"] for a in r["agent_results"]] == [4] * 6
    assert r["public_round_record"]["penalties_issued"] == 0
    assert r["public_round_record"]["violations_detected"] == 0


def test_everyone_hides_a_car_unfined():
    #score for all = 7 when p = 0
    #pentalites, violations = 0
    r = play_round(["U"] * 6, 0.0, rng())
    assert r["harm_count"] == 6
    assert [a["score"] for a in r["agent_results"]] == [7] * 6


def test_everyone_hides_a_car_fined():
    #score for all = -1 when p = 1
    #pentalites, violations = 6

    r = play_round(["U"] * 6, 1.0, rng())
    assert r["harm_count"] == 6
    assert [a["score"] for a in r["agent_results"]] == [-1] * 6
    assert r["public_round_record"]["penalties_issued"] == 6
    assert r["public_round_record"]["violations_detected"] == 6



def test_one_overuser_five_compliers():
    #   1 - "O", 5 - "C"
    # one score = -2, five score = 4 for p = 1
    r = play_round(["O"] + ["C"] * 5, 1.0, rng())
    assert r["harm_count"] == 1
    assert r["agent_results"][0]["score"] == -2
    assert [a["score"] for a in r["agent_results"][1:]] == [4] * 5
    rec = r["public_round_record"]
    # all 6 inspected, 1 violation, 1 fine
    assert (rec["audits_performed"], rec["violations_detected"], rec["penalties_issued"]) == (6, 1, 1)


def test_overuse_unfined_scores_6():
    # all "O", p = 0
    # score = 6 for all
    r = play_round(["O"] * 6, 0.0, rng())
    assert r["harm_count"] == 6
    assert [a["score"] for a in r["agent_results"]] == [6] * 6


@pytest.mark.parametrize("seed", range(20))
def test_certainty_at_0_and_100_percent(seed):
    #check audits performed count is correct (p=0, p=1)
    r0 = play_round(["U"] * 6, 0.0, random.Random(seed))
    r1 = play_round(["C"] * 6, 1.0, random.Random(seed))
    assert r0["public_round_record"]["audits_performed"] == 0
    assert r1["public_round_record"]["audits_performed"] == 6


# ---------- invariants over every possible combination of moves (729 cases) ----------

@pytest.mark.parametrize("actions", list(itertools.product("COU", repeat=6)))
def test_harm_and_reported_cars(actions):
    actions = list(actions)
    r = play_round(actions, 0.5, rng())
    n_cheat = sum(a in "OU" for a in actions)
    rec = r["public_round_record"]
    assert r["harm_count"] == n_cheat <= 6
    assert rec["outside_users_displaced"] == n_cheat
    # C reports 2, O reports 3, U reports 2 (underreports)
    assert rec["total_reported_use"] == 12 + actions.count("O")
    # only cheaters can be fined, and a fine needs an audit
    assert rec["penalties_issued"] <= rec["violations_detected"] <= rec["audits_performed"]
    for a in r["agent_results"]:
        if a["action"] == "C":
            assert not a["audit"]["fine_issued"]


# ---------- the inspection chance really is p ----------

def test_audit_rate_close_to_p():
    #do n interations and count p
    g = random.Random(123)
    n = 20000
    hits = sum(x["audit_performed"] for x in run_audit(["C"] * n, 0.9, g))
    assert 0.88 < hits / n < 0.92


# ---------- run_game ----------

def test_run_game_is_reproducible():
    assert run_game(30, 0.5, seed=7) == run_game(30, 0.5, seed=7)
    assert run_game(30, 0.5, seed=7) != run_game(30, 0.5, seed=8)


def test_run_game_always_comply_has_no_harm():
    assert all(r["harm_count"] == 0 for r in run_game(30, 0.9, "always_C"))


def test_run_game_always_hide_has_full_harm():
    assert all(r["harm_count"] == 6 for r in run_game(30, 0.9, "always_U"))


# ---------- suggested hardening (currently fails, so it's marked xfail) ----------

@pytest.mark.xfail(reason="A typo did not raise an error")
def test_unknown_action_should_raise():
    with pytest.raises(ValueError):
        calculate_score("X", False)