#!/usr/bin/env python3
"""
Evaluation script for: NFS GETATTR Analysis
"""

import re


def parse_response(response: str) -> list:
    """Parse the response to extract three integer values."""
    numbers = re.findall(r'\b(\d+)\b', response)
    return [int(n) for n in numbers[:3]] if len(numbers) >= 3 else []


def evaluate(response: str) -> dict:
    """
    Evaluate the response for NFS GETATTR analysis.

    File sizes: 4096, 10240, 2048, 3072, 5120, 12288, 1536, 2560
    Expected answers:
    - Total: 4096 + 10240 + 2048 + 3072 + 5120 + 12288 + 1536 + 2560 = 40960
    - Average: 40960 / 8 = 5120
    - Largest: 12288
    """
    expected = [40960, 5120, 12288]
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
    test_response = "40960, 5120, 12288"
    result = evaluate(test_response)
    print(f"Test result: {result}")
