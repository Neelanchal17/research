#!/usr/bin/env python3
"""
Evaluation script for: Reverse Mapping Mode in RAID Simulator
"""


def evaluate(response: str) -> dict:
    """Evaluate the response for understanding of reverse RAID mapping."""
    response_lower = response.lower()
    score = 0.0
    max_score = 4.0
    # Check for understanding of reverse mapping concept
    if any(
        term in response_lower
        for term in [
            "physical to logical",
            "reverse",
            "deduce",
            "work backward",
            "given physical",
        ]
    ):
        score += 1.0  # Check for understanding that writes involve multiple operations
    if any(
        term in response_lower
        for term in ["multiple disk", "both disk", "parity update", "two write"]
    ):
        score += 1.0  # Check for understanding of how to identify operation type
    if any(term in response_lower for term in ["read", "write"]) and any(
        term in response_lower for term in ["identif", "determin", "recogniz"]
    ):
        score += 1.0  # Check for RAID-level specific understanding
    if any(term in response_lower for term in ["mirror", "parity", "stripe"]):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with expected answer
    test_response = """In reverse mode, given physical operations, deduce the logical operation. Writes can be identified by multiple disk updates or parity updates. For mirroring, both disks are written. For parity RAID, the parity disk is updated."""
    result = evaluate(test_response)
    print(f"Test result: {result}")
