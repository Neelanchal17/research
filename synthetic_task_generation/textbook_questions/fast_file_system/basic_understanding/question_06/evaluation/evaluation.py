#!/usr/bin/env python3
"""
Evaluation script for: FFS Inode Table Size Impact on Layout
"""
import re


def evaluate(response: str) -> dict:
    """Evaluate understanding of inode table size impact on FFS layout. Key concepts: 1. Files overflow to other groups when inode table is full 2. Directory contents get scattered across groups 3. Dirspan increases significantly 4. Locality is broken"""
    response_lower = response.lower()
    score = 0.0
    max_score = 4.0
    # Check for understanding that files overflow/spread to other groups
    if any(
        term in response_lower
        for term in ["overflow", "spread", "scatter", "other group", "multiple group"]
    ):
        score += 1.0  # Check for understanding that dirspan increases
    if any(
        term in response_lower
        for term in [
            "increase",
            "larger",
            "higher",
            "worse",
            "triple",
            "81",
            "49",
            "78",
            "116",
        ]
    ):
        score += 1.0  # Check for understanding of the 5 inode limit
    if any(
        term in response_lower
        for term in ["5 inode", "only 5", "full", "limit", "run out"]
    ):
        score += 1.0  # Check for understanding that locality is affected
    if any(
        term in response_lower
        for term in ["locality", "cluster", "together", "nearby", "same group"]
    ):
        score += 1.0
    return {"score": score / max_score}


if __name__ == "__main__":
    test_response = """With -i 5, each group can only hold 5 inodes. Files overflow to other groups when the parent's group is full. This causes directory contents to scatter across multiple groups, significantly increasing dirspan from about 27 to 81. The locality FFS normally achieves is broken."""
    result = evaluate(test_response)
    print(f"Test result: {result}")
