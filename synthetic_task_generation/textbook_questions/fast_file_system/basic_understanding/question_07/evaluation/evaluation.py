#!/usr/bin/env python3
"""
Evaluation script for: FFS Directory Placement Policy with -A Flag
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate understanding of -A flag impact on FFS directory placement. Key concepts: 1. -A 2 looks at pairs of groups instead of individual groups 2. Dirspan improves (decreases) 3. Better locality when files overflow to adjacent groups 4. Understanding why this policy is beneficial"""
    response_lower = response.lower()
    score = 0.0
    max_score = 4.0
    # Check for understanding of pairs/sets of groups
    if any(
        term in response_lower
        for term in ["pair", "set", "consecutive", "adjacent", "neighbor"]
    ):
        score += 1.0  # Check for understanding that dirspan improves/decreases
    if any(
        term in response_lower
        for term in [
            "improve",
            "decrease",
            "lower",
            "smaller",
            "reduce",
            "48",
            "better",
        ]
    ):
        score += 1.0  # Check for understanding of locality benefit
    if any(
        term in response_lower
        for term in ["locality", "nearby", "close", "overflow", "adjacent group"]
    ):
        score += 1.0  # Check for explanation of why policy is good
    if any(
        term in response_lower
        for term in ["spread", "balance", "predictable", "benefit", "advantage"]
    ):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":
    test_response = """With -A 2, FFS looks at pairs of consecutive groups when placing directories. This improves dirspan because overflow goes to adjacent groups, improving locality. The average dirspan decreases from 81 to 48. This policy is good because it balances spreading directories while keeping related files nearby."""
    result = evaluate(test_response)
    print(f"Test result: {result}")
