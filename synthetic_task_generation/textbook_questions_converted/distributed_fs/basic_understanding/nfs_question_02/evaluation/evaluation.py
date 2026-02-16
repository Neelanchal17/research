#!/usr/bin/env python3
"""
Evaluation script for: NFS Operation Type Analysis
"""

import re


def parse_response(response: str) -> dict:
    """Parse the response to extract values."""
    result = {
        'total_operations': None,
        'read_write_ratio': None,
        'is_read_heavy': None
    }

    # Find all numbers in the response
    numbers = re.findall(r'[\d.]+', response)

    if len(numbers) >= 3:
        try:
            result['total_operations'] = int(float(numbers[0]))
            result['read_write_ratio'] = float(numbers[1])
            result['is_read_heavy'] = int(float(numbers[2]))
        except ValueError:
            pass

    return result


def evaluate(response: str) -> dict:
    """
    Evaluate the response for NFS operation type analysis.

    Expected answers:
    - Total operations: 847 + 156 + 423 + 89 + 12 + 8 + 34 = 1569
    - Read-to-write ratio: 847 / 156 = 5.4 (rounded to 1 decimal)
    - Is read-heavy: 1 (Yes, READ operations dominate)
    """
    expected = {
        'total_operations': 1569,
        'read_write_ratio': 5.4,
        'is_read_heavy': 1
    }

    parsed = parse_response(response)

    score = 0.0
    max_score = 3.0

    if parsed['total_operations'] == expected['total_operations']:
        score += 1.0

    if parsed['read_write_ratio'] is not None:
        # Allow some tolerance for rounding
        if abs(parsed['read_write_ratio'] - expected['read_write_ratio']) < 0.2:
            score += 1.0

    if parsed['is_read_heavy'] == expected['is_read_heavy']:
        score += 1.0

    return {"score": score / max_score}


if __name__ == "__main__":
    test_response = "1569, 5.4, 1"
    result = evaluate(test_response)
    print(f"Test result: {result}")
