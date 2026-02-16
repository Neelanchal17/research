#!/usr/bin/env python3
"""
Evaluation script for: NFS Trace Timestamp Analysis
"""

import re


def parse_response(response: str) -> dict:
    """Parse the response to extract values."""
    result = {
        'duration_ms': None,
        'ops_per_second': None,
        'year': None
    }

    numbers = re.findall(r'\b(\d+)\b', response)

    if len(numbers) >= 3:
        try:
            result['duration_ms'] = int(numbers[0])
            result['ops_per_second'] = int(numbers[1])
            result['year'] = int(numbers[2])
        except ValueError:
            pass

    return result


def evaluate(response: str) -> dict:
    """
    Evaluate the response for NFS timestamp analysis.

    Expected answers:
    - Duration: 1034787601.433721 - 1034787600.773984 = 0.659737 seconds = 660 ms (rounded)
    - Ops/sec: 1569 / 0.659737 = 2378 ops/sec (rounded)
    - Year: Unix timestamp 1034787600 = October 16, 2002
    """
    expected = {
        'duration_ms': 660,
        'ops_per_second': 2378,
        'year': 2002
    }

    parsed = parse_response(response)

    score = 0.0
    max_score = 3.0

    # Allow some tolerance for rounding
    if parsed['duration_ms'] is not None:
        if abs(parsed['duration_ms'] - expected['duration_ms']) <= 5:
            score += 1.0

    if parsed['ops_per_second'] is not None:
        if abs(parsed['ops_per_second'] - expected['ops_per_second']) <= 50:
            score += 1.0

    if parsed['year'] == expected['year']:
        score += 1.0

    return {"score": score / max_score}


if __name__ == "__main__":
    test_response = "660, 2378, 2002"
    result = evaluate(test_response)
    print(f"Test result: {result}")
