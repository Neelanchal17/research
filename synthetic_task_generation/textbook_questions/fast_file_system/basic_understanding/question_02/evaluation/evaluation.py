#!/usr/bin/env python3
"""
Evaluation script for: FFS Large File Exception Analysis with L=30
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for understanding of FFS large file exception with L=30. Key concepts: 1. File is concentrated in fewer groups (2 groups vs 10 with L=4) 2. Group 0 gets 30 blocks, group 1 gets 10 blocks 3. Understanding the tradeoff (contiguity vs locality preservation)"""
    response_lower = response.lower()
    score = 0.0
    max_score = 4.0
    # Check for understanding that file is in fewer groups
    if any(
        term in response_lower
        for term in [
            "2 groups",
            "two groups",
            "fewer groups",
            "concentrated",
            "less spread",
        ]
    ):
        score += 1.0  # Check for correct block distribution (30 in first group, 10 in second)
    if re.search(r"30\s*blocks?", response_lower) and re.search(
        r"10\s*blocks?", response_lower
    ):
        score += 1.0  # Check for comparison with L=4
    if any(
        term in response_lower
        for term in [
            "differ",
            "compar",
            "l=4",
            "l 4",
            "-l 4",
            "unlike",
            "instead of 10",
        ]
    ):
        score += 1.0  # Check for understanding of tradeoff
    if any(
        term in response_lower
        for term in [
            "tradeoff",
            "trade-off",
            "contiguous",
            "locality",
            "sequential",
            "performance",
        ]
    ):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with a sample response
    test_response = """With L=30, the file is concentrated in just 2 groups. Group 0 gets 30 blocks and group 1 gets the remaining 10 blocks. This differs from L=4 where all 10 groups were used. The tradeoff is between file contiguity and preserving locality for other files."""
    result = evaluate(test_response)
    print(f"Test result: {result}")
