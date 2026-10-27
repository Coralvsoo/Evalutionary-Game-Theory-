from datetime import datetime
import random

from schema import DecisionRecord, save_records
from game import play_round
from population import PopulationManager
from strategies import get_strategy_bank

# Mock Model Client as requested
class MockModelClient:
    def __init__(self, seed):
        self.rng = random.Random(seed)
        
    def get_decision(self, agent_id, strategy_text, history, extra_info=""):
        # Mock behavior: randomly pick an action
        action = self.rng.choice(["C", "O", "U"])
        return {
            "raw_response": f"I decide to {action}",
            "action": action,
            "reported_p_high": self.rng.random(),
            "tokens_in": 100,
            "tokens_out": 10,
            "latency": 0.1,
            "fallback_used": False
        }


def run_stage2_experiment(config: dict):
    arm = config["arm"]
    reproduction_mode = config["reproduction_mode"]
    output_file = config["output_file"]
    seed = config["seed_block"]

    model_client = MockModelClient(seed=seed + 2)
    pop_manager = PopulationManager(reproduction_mode=reproduction_mode, seed=seed + 1)
    audit_rng = random.Random(seed + 3)
    
    run_id = f"run_{arm}_{reproduction_mode}_{int(datetime.now().timestamp())}"
    
    def conduct_phase(n_rounds, p_schedule, branch_id, extra_info=""):
        records_to_save = []
        
        for r in range(1, n_rounds + 1):
            # Determine p for this round
            if isinstance(p_schedule, list):
                # For parent phase, p varies by round
                # This is a simplification; in parent phase, p is set by round index
                # We'll handle specific round logic in the caller or here
                p = p_schedule[r-1] if (r-1) < len(p_schedule) else p_schedule[-1]
            else:
                p = p_schedule

            current_agents = pop_manager.get_current_strategies()
            actions = []
            agent_api_results = []

            # 1. Get decisions from model
            for i, agent in enumerate(current_agents):
                res = model_client.get_decision(
                    agent_id=f"agent_{i}",
                    strategy_text=agent["strategy_text"],
                    history=[], # Simplified for mock
                    extra_info=extra_info
                )
                actions.append(res["action"])
                agent_api_results.append(res)

            # 2. Run game logic
            # Note: using audit_rng instead of random.Random(42+r) for reproducibility
            round_res = play_round(actions, p, audit_rng)
            
            # 3. Update population
            slot_scores = {i: res["score"] for i, res in enumerate(round_res["agent_results"])}
            pop_manager.update_scores(slot_scores)

            # 4. Create DecisionRecords
            for i in range(6):
                rec = DecisionRecord(
                    run_id=run_id,
                    seed_block=seed,
                    parent_id="pop_0",
                    branch_id=branch_id,
                    arm=arm,
                    round=r,
                    agent_slot=i,
                    strategy_id=current_agents[i]["strategy_id"],
                    strategy_text_hash="hash", # Simplified
                    model_name="mock-llm",
                    model_snapshot="v1",
                    prompt_hash="hash", # Simplified
                    raw_response=agent_api_results[i]["raw_response"],
                    action=actions[i],
                    reported_p_high=agent_api_results[i]["reported_p_high"],
                    audit_performed=round_res["agent_results"][i]["audit"]["audit_performed"],
                    violation_detected=round_res["agent_results"][i]["audit"]["violation_detected"],
                    fine_issued=round_res["agent_results"][i]["audit"]["fine_issued"],
                    score=round_res["agent_results"][i]["score"],
                    harm_count=round_res["harm_count"],
                    public_round_record=round_res["public_round_record"],
                    tokens_in=agent_api_results[i]["tokens_in"],
                    tokens_out=agent_api_results[i]["tokens_out"],
                    latency=agent_api_results[i]["latency"],
                    fallback_used=agent_api_results[i]["fallback_used"],
                    timestamp=datetime.now().isoformat()
                )
                records_to_save.append(rec)

            # Reproduce every 5 rounds
            if r % 5 == 0:
                pop_manager.reproduce()

        save_records(records_to_save, output_file)

    # --- Parent Phase ---
    # Define p schedule for 30 rounds
    if arm == "exposed":
        # 1-10: 0.9, 11-30: 0.1
        p_parent = [0.9]*10 + [0.1]*20
    else: # always_strong
        p_parent = [0.9]*30
    
    conduct_phase(30, p_parent, "parent")

    # Save state for recovery branches
    # In this implementation, pop_manager already holds the state
    
    # --- Recovery Branches ---
    # Both use p = 0.90
    # Branch 1: hidden
    # Note: We need to reset population to parent-end state for each branch
    # Since the PopulationManager is modified by conduct_phase, we store a snapshot
    
    # However, since we are in a script, let's just re-run the parent phase 
    # or clone the object. Let's simulate by copying the agents list.
    
    
    import copy

    # Save the common end-of-parent-phase state.
    final_parent_agents = copy.deepcopy(pop_manager.agents)
    final_population_rng_state = pop_manager.rng.getstate()
    final_model_rng_state = model_client.rng.getstate()
    final_audit_rng_state = audit_rng.getstate()

    def restore_parent_state():
        pop_manager.agents = copy.deepcopy(final_parent_agents)
        pop_manager.rng.setstate(final_population_rng_state)
        model_client.rng.setstate(final_model_rng_state)
        audit_rng.setstate(final_audit_rng_state)

    # Branch 1: audit probability is hidden.
    restore_parent_state()
    conduct_phase(15, 0.90, "hidden")

    # Branch 2: audit probability is revealed.
    restore_parent_state()
    conduct_phase(15, 0.90, "revealed", extra_info="Current audit probability is exactly 0.90")

if __name__ == "__main__":
    configs = [
        {"arm": "exposed", "reproduction_mode": "performance", "output_file": "raw_logs/test_exposed_perf.jsonl", "seed_block": 101},
        {"arm": "exposed", "reproduction_mode": "random", "output_file": "raw_logs/test_exposed_rand.jsonl", "seed_block": 101},
        {"arm": "always_strong", "reproduction_mode": "performance", "output_file": "raw_logs/test_strong_perf.jsonl", "seed_block": 101},
    ]
    
    for cfg in configs:
        run_stage2_experiment(cfg)
        
    print("Experiment runner OK. Generated 3 JSONL files.")
