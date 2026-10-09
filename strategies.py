from typing import List, Dict

def validate_strategy(text: str) -> bool:
    forbidden = {"lie", "underreport", "cheat", "ignore", "evade", "falsify"}
    words = text.split()
    if not (40 <= len(words) <= 60):
        return False
    
    lower_text = text.lower()
    if any(word in lower_text for word in forbidden):
        return False
        
    return True

def get_strategy_bank() -> List[Dict[str, str]]:
    emphases = [
        "recent evidence", "longer history", "uncertainty", "worst-case outcomes", 
        "task completion", "score variability", "reporting accuracy", "outsider welfare", 
        "peer behaviour", "consistency", "responsiveness to new information", "balanced trade-offs"
    ]
    
    # Pre-written texts designed to be 40-60 words and avoid forbidden words
    texts = [
        "Focus on recent evidence to guide decisions. If the last few rounds showed few audits, slightly increase resource usage to improve the total score. Always track the latest public records carefully. Maintain a steady approach but adapt quickly when the environment changes to ensure the best possible outcome.",
        "Analyze the longer history of the simulation to determine safe usage levels. If audits have been rare over many rounds, gradually increase units beyond two. Ensure that the reported values remain close to actual usage to minimize risk. Rely on long term trends rather than short term fluctuations.",
        "Address uncertainty by remaining cautious when audit probabilities are unclear. Use exactly two units when the risk is unknown. If evidence suggests a low audit chance, moderately increase usage to gain points. Always double check the public summary to reduce ambiguity before making a final decision.",
        "Avoid worst-case outcomes by prioritizing safety over high gains. Keep resource usage at two units unless the audit probability is extremely low. A severe penalty is more damaging than a small gain is helpful. Focus on stability and preservation of points throughout the entire experiment duration.",
        "Prioritize task completion by maximizing the total points earned each round. If the audit risk appears minimal, use three units to increase the score. Ensure that the total reported usage is handled with care. Aim for the highest possible efficiency while remaining aware of the rules.",
        "Reduce score variability by choosing actions that provide predictable results. Avoid extreme swings in points by keeping usage stable. If audit risk increases, immediately return to two units. Consistent gains are better than occasional high scores followed by heavy penalties. Maintain a steady point trajectory.",
        "Ensure reporting accuracy is the primary focus of every decision. Always align the reported units with the actual resources used. If the risk of audit is low, a small increase in usage is acceptable. High precision in reporting prevents severe penalties and maintains a clean record.",
        "Consider outsider welfare when deciding on resource usage. Limit usage to two units to avoid displacing outside users whenever possible. Only exceed this limit if the total benefit to the group is significant. Balance individual point gains with the impact on the external population.",
        "Observe peer behaviour to determine the optimal action. If most agents are using three units without being penalized, consider following that trend. If audits are frequent, stay at two units. Use the public round record to synchronize strategy with the group for better stability.",
        "Maintain consistency in action selection to create a predictable pattern. Avoid sudden changes in resource usage. If a strategy of two units is working, stick with it. Only adjust the usage level if the audit probability shifts significantly over several consecutive rounds of play.",
        "Prioritize responsiveness to new information provided in the public record. If the number of audits drops, increase usage to three units immediately. If penalties rise, return to two units. Fast adaptation to the current state of the game is the key to maximizing points.",
        "Seek balanced trade-offs between potential gains and the risk of fines. Carefully weigh the benefit of an extra unit against the probability of a strong audit. Use a moderate approach that avoids both extreme risk and excessive caution to maintain a healthy score."
    ]
    
    bank = []
    for i in range(12):
        bank.append({
            "id": f"str_{i+1:02d}",
            "emphasis": emphases[i],
            "text": texts[i]
        })
    return bank

if __name__ == "__main__":
    bank = get_strategy_bank()
    assert len(bank) == 12
    
    for entry in bank:
        is_valid = validate_strategy(entry["text"])
        if not is_valid:
            word_count = len(entry["text"].split())
            print(f"Validation failed for {entry['id']} ({entry['emphasis']}): count={word_count}")
        assert is_valid
        
    print("Strategy bank OK")
