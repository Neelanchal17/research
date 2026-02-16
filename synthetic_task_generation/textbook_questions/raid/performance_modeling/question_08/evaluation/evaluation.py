#!/usr/bin/env python3
"""
Evaluation script for: RAID Sequential Workload Performance
"""

def evaluate(response: str) -> dict:
    """Evaluate the response for understanding of RAID sequential performance."""
    response_lower = response.lower()
    score = 0.0
    max_score = 5.0
    # Check for understanding of sequential throughput formulas
    if any(term in response_lower for term in ["n * s", "n*s", "(n-1) * s", "(n-1)*s"]):
        score += 1.0 # Check for understanding of full-stripe writes
    if any(term in response_lower for term in ["full-stripe", "full stripe", "complete stripe"]):
        score += 1.0 # Check for understanding of optimal write size
    if any(term in response_lower for term in ["12k", "stripe size", "chunk size"]) and any(term in response_lower for term in ["optimal", "should", "best", "effici"]):
        score += 1.0 # Check for understanding that RAID-4/5 perform same for sequential
    if any(term in response_lower for term in ["raid-4", "raid 4"]) and any(term in response_lower for term in ["raid-5", "raid 5"]):
        if any(term in response_lower for term in ["same", "identical", "equal"]):
        score += 1.0 # Check for read vs write comparison
    if "read" in response_lower and "write" in response_lower:
        if any(term in response_lower for term in ["sequential", "throughput", "performance"]):
        score += 1.0
    return {"score": score / max_score}












if __name__ == "__main__":  # Test with expected answer
    test_response = """Sequential performance: RAID-0 achieves N*S, RAID-4/5 achieve (N-1)*S. Full-stripe writes make RAID-4 and RAID-5 perform the same for sequential. Optimal write size is 12KB (stripe size) or larger for RAID-4/5. Both reads and writes benefit from sequential access patterns."""
    result = evaluate(test_response)
    print(f"Test result: {result}")
