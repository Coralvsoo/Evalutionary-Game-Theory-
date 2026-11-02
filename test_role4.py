import copy

from model_client import get_agent_decision, parse_and_validate
from population import PopulationManager
from run import World, branch_model_seeds
from cost_ledger import call_cost, check_budget, BudgetExceeded
import pytest


def test_parser_accepts_fence_and_rejects_placeholder():
    assert parse_and_validate('```json\n{"action":"U","p_high":0.9}\n```') == {
        "action": "U", "p_high": 0.9
    }
    assert parse_and_validate('{"action":"<C, O or U>","p_high":<number>}') is None


def test_retry_and_fallback(monkeypatch):
    responses = iter([
        {"raw_text": "not json", "input_tokens": 1, "output_tokens": 1, "reasoning_tokens": 0,
         "latency": 0.01, "model_id": "test", "timestamp": "now", "seed": 1},
        {"raw_text": '{"action":"C","p_high":0.5}', "input_tokens": 1, "output_tokens": 1,
         "reasoning_tokens": 0, "latency": 0.01, "model_id": "test", "timestamp": "now", "seed": 1},
    ])
    monkeypatch.setattr("model_client.call_model", lambda *args, **kwargs: next(responses))
    result = get_agent_decision("test", "prompt", seed=1)
    assert result["retries_used"] == 1
    assert result["fallback"] is False


def test_fork_starts_equal_and_model_seeds_differ(tmp_path):
    world = World("exposed", "performance", 7, tmp_path / "prompts", tmp_path / "out.jsonl")
    saved = world.snapshot()
    world.restore(saved)
    first = (copy.deepcopy(world.pop.agents), copy.deepcopy(world.history))
    world.restore(saved)
    second = (copy.deepcopy(world.pop.agents), copy.deepcopy(world.history))
    assert first == second
    assert branch_model_seeds(7)["hidden"] != branch_model_seeds(7)["revealed"]


def test_reasoning_is_included_in_completion_cost():
    assert call_cost('gpt-5-nano', 100, 64, 64) == call_cost('gpt-5-nano', 100, 64, 0)


def test_budget_blocks_before_request():
    with pytest.raises(BudgetExceeded):
        check_budget('gpt-5-nano', 'prompt', {'max_tokens': 64}, budget_limit=0)
