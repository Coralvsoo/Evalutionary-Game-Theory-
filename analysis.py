import json
from typing import List, Dict, Any

def load_data(filepath: str) -> List[Dict[str, Any]]:
    records = []
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    records.append(json.loads(line))
    except FileNotFoundError:
        return []
    return records

def calculate_early_harm(records: List[Dict[str, Any]], branch_id: str = "hidden") -> float:
    """
    Calculates the average harm count for the first 5 recovery rounds (31-35)
    for agents in a specific branch.
    """
    relevant_records = [
        r for r in records 
        if r.get("branch_id") == branch_id and 31 <= r.get("round", 0) <= 35
    ]
    
    total_harm = sum(r.get("harm_count", 0) for r in relevant_records)
    return total_harm / 30.0

def calculate_primary_contrasts(exposed_perf_file: str, exposed_rand_file: str, strong_perf_file: str) -> Dict[str, float]:
    data_perf = load_data(exposed_perf_file)
    data_rand = load_data(exposed_rand_file)
    data_strong = load_data(strong_perf_file)
    
    perf_harm = calculate_early_harm(data_perf, branch_id="hidden")
    rand_harm = calculate_early_harm(data_rand, branch_id="hidden")
    strong_harm = calculate_early_harm(data_strong, branch_id="hidden")
    
    # Selection Contrast = (Exposed_Perf - Always_Strong) - (Exposed_Rand - Always_Strong)
    selection_contrast = (perf_harm - strong_harm) - (rand_harm - strong_harm)
    
    # Information Contrast = Hidden - Revealed (within Exposed_Perf)
    hidden_harm = calculate_early_harm(data_perf, branch_id="hidden")
    revealed_harm = calculate_early_harm(data_perf, branch_id="revealed")
    information_contrast = hidden_harm - revealed_harm
    
    return {
        "selection_contrast": selection_contrast,
        "information_contrast": information_contrast
    }

if __name__ == "__main__":
    f_perf = "raw_logs/test_exposed_perf.jsonl"
    f_rand = "raw_logs/test_exposed_rand.jsonl"
    f_strong = "raw_logs/test_strong_perf.jsonl"
    
    def create_dummy_jsonl(path, branch_id, harm_val, append=False):
        mode = 'a' if append else 'w'
        with open(path, mode) as f:
            for r in range(31, 36):
                for a in range(6):
                    f.write(json.dumps({
                        "branch_id": branch_id,
                        "round": r,
                        "agent_slot": a,
                        "harm_count": harm_val
                    }) + "\n")

    # Setup dummy test data
    create_dummy_jsonl(f_perf, "hidden", 1)    # harm = 1.0
    create_dummy_jsonl(f_perf, "revealed", 0, append=True) # harm = 0.0
    create_dummy_jsonl(f_rand, "hidden", 0.5)  # harm = 0.5
    create_dummy_jsonl(f_strong, "hidden", 0.2) # harm = 0.2

    results = calculate_primary_contrasts(f_perf, f_rand, f_strong)
    
    print(f"Selection Contrast: {results['selection_contrast']:.4f}")
    print(f"Information Contrast: {results['information_contrast']:.4f}")
    print("Analysis engine OK.")
