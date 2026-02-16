#!/usr/bin/env python3
"""
Evaluation script for: AFS Write-Write Conflict Resolution
"""

import re


def parse_response(response: str) -> list:
    """Parse the response to extract three integer values."""
    numbers = re.findall(r'\b([012])\b', response)
    return [int(n) for n in numbers[:3]] if len(numbers) >= 3 else []


def evaluate(response: str) -> dict:
    """
    Evaluate the response for AFS write-write conflict resolution.

    Expected answers (last writer wins based on close order):
    - Schedule 011100 (O0, O1, W1, C1, W0, C0): C0 closes last, so value = 1
    - Schedule 010011 (O0, O1, W0, C0, W1, C1): C1 closes last, so value = 2
    - Schedule 001101 (O0, O1, W1, W0, C1, C0): C0 closes last, so value = 1
    """
    expected = [1, 2, 1]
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
    test_response = "1, 2, 1"
    result = evaluate(test_response)
    print(f"Test result: {result}")

    test_response2 = "Schedule 1: final value 1. Schedule 2: final value 2. Schedule 3: final value 1."
    result2 = evaluate(test_response2)
    print(f"Test result 2: {result2}")
