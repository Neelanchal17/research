#!/usr/bin/env python3
"""
Evaluation script for: FFS Dirspan Metric Analysis
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate understanding of FFS dirspan metric. Key concepts: 1. Understanding what dirspan measures (spread within directory) 2. Knowing the dirspan values for the three directories 3. Understanding that FFS does a good job minimizing dirspan 4. Understanding why (files placed near parent directory)"""
    response_lower = response.lower()
    score = 0.0
    max_score = 4.0
    # Check for understanding of dirspan definition
    if any(
        term in response_lower
        for term in ["distance", "spread", "max", "directory", "within"]
    ):
        score += 1.0  # Check for mention of actual dirspan values or approximations
    if any(term in response_lower for term in ["28", "20", "34", "27", "average"]):
        score += 1.0  # Check for assessment of FFS performance
    if any(
        term in response_lower
        for term in ["good job", "well", "small", "low", "effective", "excellent"]
    ):
        score += 1.0  # Check for understanding of why FFS achieves low dirspan
    if any(
        term in response_lower
        for term in ["same group", "parent", "cluster", "near", "locality", "together"]
    ):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":
    test_response = """Dirspan measures the spread of files within a directory. The dirspan values are: / has 28, /j has 20, /t has 34. FFS does a good job minimizing dirspan because files are placed in the same group as their parent directory, keeping related files together."""
    result = evaluate(test_response)
    print(f"Test result: {result}")
