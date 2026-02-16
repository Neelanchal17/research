#!/usr/bin/env python3
"""
Evaluation script for: FFS Filespan Metric Analysis
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate the response for understanding of FFS filespan metric. Key concepts: 1. Understanding what filespan measures (max distance between blocks) 2. -L 4 has large filespan (spread across groups) 3. -L 100 has small filespan (concentrated) 4. Relationship: higher -L = smaller filespan"""
    response_lower = response.lower()
    score = 0.0
    max_score = 4.0
    # Check for understanding of filespan definition
    if any(
        term in response_lower
        for term in ["distance", "spread", "max", "between blocks", "inode"]
    ):
        score += 1.0  # Check for understanding that L=4 has large filespan
    if (
        "l=4" in response_lower or "l 4" in response_lower or "-l 4" in response_lower
    ) and any(
        term in response_lower
        for term in ["large", "high", "big", "spread", "10 groups", "all groups"]
    ):
        score += 1.0  # Check for understanding that L=100 has small filespan
    if (
        "l=100" in response_lower
        or "l 100" in response_lower
        or "-l 100" in response_lower
    ) and any(
        term in response_lower
        for term in ["small", "low", "concentrated", "one group", "1 group", "fewer"]
    ):
        score += 1.0  # Check for understanding the relationship
    if any(
        term in response_lower
        for term in [
            "higher l",
            "increase",
            "low to high",
            "inverse",
            "smaller filespan",
        ]
    ):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":  # Test with a sample response
    test_response = """Filespan measures the max distance between blocks. With L=4, the filespan is large because the file is spread across 10 groups. With L=100, the filespan is small because the file is concentrated in one group. Higher L values result in smaller filespan."""
    result = evaluate(test_response)
    print(f"Test result: {result}")
