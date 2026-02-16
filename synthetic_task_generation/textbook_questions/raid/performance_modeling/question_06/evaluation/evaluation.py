#!/usr/bin/env python3
"""
Evaluation script for: RAID Performance Scaling with Number of Disks
"""

def evaluate(response: str) -> dict:
    """Evaluate the response for understanding of RAID scaling with disk count."""
    response_lower = response.lower()
    score = 0.0
    max_score = 4.0
    # Check for understanding of linear scaling
    if any(term in response_lower for term in ["linear", "scale", "proportion"]):
        score += 1.0 # Check for understanding that RAID-4 has N-1 scaling
    if "raid-4" in response_lower or "raid 4" in response_lower:
        if any(term in response_lower for term in ["n-1", "n - 1", "one less", "minus 1", "parity"]):
        score += 1.0 # Check for understanding that performance improves with more disks
    if any(term in response_lower for term in ["more disk", "increase disk", "adding disk"]):
        if any(term in response_lower for term in ["faster", "improve", "better", "decrease time"]):
        score += 1.0 # Check for specific scaling numbers or formulas
    if any(term in response_lower for term in ["4r", "8r", "16r", "n*r", "n * r"]):
        score += 1.0
    return {"score": score / max_score}












if __name__ == "__main__":  # Test with expected answer
    test_response = """RAID performance scales linearly with disk count. RAID-4 scales with N-1 disks due to parity overhead. More disks means faster completion as load is distributed. RAID-0 with 4 disks gives 4R, 8 disks gives 8R throughput."""
    result = evaluate(test_response)
    print(f"Test result: {result}")
