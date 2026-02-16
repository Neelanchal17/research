#!/usr/bin/env python3
"""
Evaluation script for: Request Size Effects on RAID I/O Patterns
"""


def evaluate(response: str) -> dict:
    """Evaluate the response for understanding of request size effects."""
    response_lower = response.lower()
    score = 0.0
    max_score = 5.0
    # Check for understanding of full-stripe writes
    if any(
        term in response_lower
        for term in ["full-stripe", "full stripe", "entire stripe", "complete stripe"]
    ):
        score += 1.0  # Check for understanding of read-modify-write overhead
    if any(
        term in response_lower
        for term in ["read-modify-write", "read modify write", "rmw"]
    ):
        score += 1.0  # Check for understanding that larger requests can span more disks
    if any(
        term in response_lower
        for term in ["span", "multiple disk", "more disk", "across disk"]
    ):
        score += 1.0  # Check for understanding of stripe size and efficiency
    if any(
        term in response_lower
        for term in ["stripe size", "12k", "stripe boundary", "aligned"]
    ):
        score += 1.0  # Check for understanding of sequential workload benefits
    if "sequential" in response_lower and any(
        term in response_lower for term in ["efficient", "better", "improve", "benefit"]
    ):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """Full-stripe writes are more efficient for RAID-4/5. They avoid the read-modify-write overhead for parity. Larger requests span multiple disks. With 4 disks, 12K aligns with stripe size. Sequential workloads naturally achieve full-stripe writes and are more efficient."""
    result = evaluate(test_response)
    print(f"Test result: {result}")
