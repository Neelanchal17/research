#!/usr/bin/env python3
"""
Evaluation script for: NFS Request Latency Analysis
"""

import re


def parse_response(response: str) -> dict:
    """Parse the response to extract values."""
    result = {
        'avg_getattr_ms': None,
        'max_write_ms': None,
        'overall_avg_ms': None
    }

    numbers = re.findall(r'[\d.]+', response)

    if len(numbers) >= 3:
        try:
            result['avg_getattr_ms'] = float(numbers[0])
            result['max_write_ms'] = float(numbers[1])
            result['overall_avg_ms'] = float(numbers[2])
        except ValueError:
            pass

    return result


def evaluate(response: str) -> dict:
    """
    Evaluate the response for NFS latency analysis.

    Expected answers:
    - Avg GETATTR: (0.5+0.8+0.6+0.4+0.7+1.2+0.5+0.9+0.6+0.8)/10 = 7.0/10 = 0.70 ms
    - Max WRITE: 12.5 ms
    - Overall avg: sum of all / 30 = (7.0 + 32.5 + 66.6) / 30 = 106.1 / 30 = 3.54 ms
    """
    # Calculate expected values
    getattr = [0.5, 0.8, 0.6, 0.4, 0.7, 1.2, 0.5, 0.9, 0.6, 0.8]
    read = [2.1, 3.5, 2.8, 4.2, 2.5, 3.1, 2.9, 5.8, 3.2, 2.4]
    write = [4.5, 6.2, 5.1, 8.3, 5.8, 7.4, 6.1, 12.5, 5.9, 4.8]

    expected = {
        'avg_getattr_ms': round(sum(getattr) / len(getattr), 2),  # 0.70
        'max_write_ms': max(write),  # 12.5
        'overall_avg_ms': round((sum(getattr) + sum(read) + sum(write)) / 30, 2)  # 3.54
    }

    parsed = parse_response(response)

    score = 0.0
    max_score = 3.0

    if parsed['avg_getattr_ms'] is not None:
        if abs(parsed['avg_getattr_ms'] - expected['avg_getattr_ms']) <= 0.05:
            score += 1.0

    if parsed['max_write_ms'] is not None:
        if abs(parsed['max_write_ms'] - expected['max_write_ms']) <= 0.1:
            score += 1.0

    if parsed['overall_avg_ms'] is not None:
        if abs(parsed['overall_avg_ms'] - expected['overall_avg_ms']) <= 0.1:
            score += 1.0

    return {"score": score / max_score}


if __name__ == "__main__":
    test_response = "0.70, 12.5, 3.54"
    result = evaluate(test_response)
    print(f"Test result: {result}")
