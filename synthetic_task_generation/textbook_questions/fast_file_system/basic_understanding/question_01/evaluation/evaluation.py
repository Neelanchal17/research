#!/usr/bin/env python3
"""
Evaluation script for: FFS Large File Exception Analysis with L=4
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for understanding of FFS large file exception with L=4. Key concepts that should be mentioned: 1. File is spread across multiple groups (not just one) 2. 4 blocks per group (due to -L 4) 3. All 10 groups are used (40 blocks / 4 = 10 groups) 4. Understanding that large file exception prevents filling one group"""
    response_lower = response.lower()
    score = 0.0
    max_score = 4.0
    # Check for understanding that file is spread across groups
    if any(
        term in response_lower
        for term in [
            "spread",
            "distributed",
            "across",
            "multiple groups",
            "all groups",
            "10 groups",
        ]
    ):
        score += 1.0  # Check for correct number of blocks per group (4)
    if (
        re.search(r"4\s*blocks?\s*(per|each|in)", response_lower)
        or "4 blocks" in response_lower
    ):
        score += 1.0  # Check for understanding all groups are used
    if any(
        term in response_lower
        for term in ["all 10", "every group", "group 0", "group 9", "all groups"]
    ):
        score += 1.0  # Check for explanation of why (large file exception purpose)
    if any(
        term in response_lower
        for term in [
            "exception",
            "prevent",
            "preserv",
            "locality",
            "filling",
            "monopol",
        ]
    ):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with a sample response
    test_response = """With L=4, the 40-block file is spread across all 10 groups with 4 blocks per group. This prevents the file from filling up group 0 and preserves locality for other files."""
    result = evaluate(test_response)
    print(f"Test result: {result}")
