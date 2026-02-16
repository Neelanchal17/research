#!/usr/bin/env python3
"""
Evaluation script for: NFS Client Traffic Matrix Analysis
"""

import re


def parse_response(response: str) -> dict:
    """Parse the response to extract values."""
    result = {
        'client_b_percent': None,
        'top2_percent': None,
        'is_skewed': None
    }

    numbers = re.findall(r'[\d.]+', response)

    if len(numbers) >= 3:
        try:
            result['client_b_percent'] = float(numbers[0])
            result['top2_percent'] = float(numbers[1])
            result['is_skewed'] = int(float(numbers[2]))
        except ValueError:
            pass

    return result


def evaluate(response: str) -> dict:
    """
    Evaluate the response for NFS client traffic matrix analysis.

    Expected answers:
    - Client B percent: 641 / 1426 * 100 = 44.95% = 45.0%
    - Top 2 percent: (490 + 641) / 1426 * 100 = 79.3%
    - Is skewed: 1 (yes, 79.3% > 70%)
    """
    expected = {
        'client_b_percent': 45.0,
        'top2_percent': 79.3,
        'is_skewed': 1
    }

    parsed = parse_response(response)

    score = 0.0
    max_score = 3.0

    if parsed['client_b_percent'] is not None:
        if abs(parsed['client_b_percent'] - expected['client_b_percent']) <= 0.5:
            score += 1.0

    if parsed['top2_percent'] is not None:
        if abs(parsed['top2_percent'] - expected['top2_percent']) <= 0.5:
            score += 1.0

    if parsed['is_skewed'] == expected['is_skewed']:
        score += 1.0

    return {"score": score / max_score}


if __name__ == "__main__":
    test_response = "45.0, 79.3, 1"
    result = evaluate(test_response)
    print(f"Test result: {result}")
