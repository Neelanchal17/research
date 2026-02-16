#!/usr/bin/env python3
"""
Evaluation script for: AFS Schedule Interleaving Analysis
"""

import re


def parse_response(response: str) -> dict:
    """Parse the response to extract three integer values."""
    # Try to find three integers in the response
    numbers = re.findall(r'\b(\d+)\b', response)

    result = {
        'total_interleavings': None,
        'interleavings_read_0': None,
        'interleavings_read_1': None
    }

    if len(numbers) >= 3:
        result['total_interleavings'] = int(numbers[0])
        result['interleavings_read_0'] = int(numbers[1])
        result['interleavings_read_1'] = int(numbers[2])

    return result


def evaluate(response: str) -> dict:
    """
    Evaluate the response for AFS interleaving analysis.

    Expected answers:
    - Total interleavings: C(6,3) = 20
    - Interleavings where Client 1 reads 0: 10 (when c1 opens before c0 closes)
    - Interleavings where Client 1 reads 1: 10 (when c1 opens after c0 closes)
    """
    expected = {
        'total_interleavings': 20,
        'interleavings_read_0': 10,
        'interleavings_read_1': 10
    }

    parsed = parse_response(response)

    score = 0.0
    max_score = 3.0

    if parsed['total_interleavings'] == expected['total_interleavings']:
        score += 1.0
    if parsed['interleavings_read_0'] == expected['interleavings_read_0']:
        score += 1.0
    if parsed['interleavings_read_1'] == expected['interleavings_read_1']:
        score += 1.0

    return {"score": score / max_score}


if __name__ == "__main__":
    test_response = "20, 10, 10"
    result = evaluate(test_response)
    print(f"Test result: {result}")

    test_response2 = "Total: 20 interleavings. Client 1 reads 0 in 10 cases, reads 1 in 10 cases."
    result2 = evaluate(test_response2)
    print(f"Test result 2: {result2}")
