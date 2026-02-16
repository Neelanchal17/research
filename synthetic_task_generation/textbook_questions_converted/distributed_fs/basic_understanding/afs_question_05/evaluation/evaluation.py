#!/usr/bin/env python3
"""
Evaluation script for: AFS Specific Schedule Analysis
"""

import re


def parse_response(response: str) -> list:
    """Parse the response to extract three integer values."""
    numbers = re.findall(r'\b([01])\b', response)
    return [int(n) for n in numbers[:3]] if len(numbers) >= 3 else []


def evaluate(response: str) -> dict:
    """
    Evaluate the response for AFS schedule analysis.

    Expected answers:
    - Schedule 010101: Client 1 reads 0 (C1 opens before C0 closes)
    - Schedule 000111: Client 1 reads 1 (C0 completes entirely first, C1 opens after)
    - Schedule 111000: Client 1 reads 0 (C1 completes entirely before C0 even writes)
    """
    expected = [0, 1, 0]
    parsed = parse_response(response)

    if len(parsed) < 3:
        return {"score": 0.0}

    score = 0.0
    max_score = 3.0

    for i in range(3):
        if parsed[i] == expected[i]:
            score += 1.0

    return {"score": score / max_score}


if __name__ == "__main__":
    test_response = "0, 1, 0"
    result = evaluate(test_response)
    print(f"Test result: {result}")

    test_response2 = "For schedule 010101: 0. For schedule 000111: 1. For schedule 111000: 0."
    result2 = evaluate(test_response2)
    print(f"Test result 2: {result2}")
