#!/usr/bin/env python3
"""
Evaluation script for: FFS Contiguous Allocation Policy
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate understanding of FFS contiguous allocation policy. Key concepts: 1. -C requires contiguous free blocks before allocating 2. Small gaps are skipped 3. Files become more contiguous 4. Impact on span metrics and performance"""
    response_lower = response.lower()
    score = 0.0
    max_score = 4.0
    # Check for understanding that -C requires contiguous blocks
    if any(
        term in response_lower
        for term in ["contiguous", "consecutive", "continuous", "adjacent"]
    ):
        score += 1.0  # Check for understanding that gaps are skipped
    if any(
        term in response_lower
        for term in ["skip", "avoid", "pass over", "gap", "hole", "single block"]
    ):
        score += 1.0  # Check for understanding of increasing -C effect
    if any(
        term in response_lower
        for term in ["increase", "larger", "more contiguous", "-c 2", "-c 3"]
    ):
        score += (
            1.0  # Check for understanding of tradeoff or impact on spans/performance
        )
    if any(
        term in response_lower
        for term in [
            "sequential",
            "performance",
            "filespan",
            "dirspan",
            "tradeoff",
            "trade-off",
        ]
    ):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":
    test_response = """With -C 2, FFS requires 2 contiguous free blocks before allocating. This causes it to skip single-block gaps and place files contiguously. As -C increases, files become more contiguous but may start at higher addresses. The tradeoff is between sequential read performance (better with -C) and span metrics (slightly worse)."""
    result = evaluate(test_response)
    print(f"Test result: {result}")
