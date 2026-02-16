#!/usr/bin/env python3
"""
Evaluation script for: Computing Basic Checksums
Tests checksum calculations for data values [216, 194, 107, 214]
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def compute_expected_values():
    """Compute expected checksum values for [216, 194, 107, 214]"""
    data = [216, 194, 107, 214]

    # Additive checksum: sum mod 256
    additive = sum(data) % 256  # 731 % 256 = 219

    # XOR checksum
    xor_result = 0
    for byte in data:
        xor_result ^= byte
    # 216 ^ 194 = 26, 26 ^ 107 = 113, 113 ^ 214 = 167

    # Fletcher checksum
    a, b = 0, 0
    for byte in data:
        a = (a + byte) % 255
        b = (b + a) % 255
    # After 216: a=216, b=216
    # After 194: a=155 (410%255), b=116 (371%255)
    # After 107: a=7 (262%255), b=123
    # After 214: a=221, b=89 (344%255)

    return {
        'additive_checksum': additive,
        'xor_checksum': xor_result,
        'fletcher_a': a,
        'fletcher_b': b
    }


def evaluate_llm_response(response: Response_structure):
    """Evaluate the response against expected values"""
    expected = compute_expected_values()

    results = {
        'additive_correct': response.additive_checksum == expected['additive_checksum'],
        'xor_correct': response.xor_checksum == expected['xor_checksum'],
        'fletcher_a_correct': response.fletcher_a == expected['fletcher_a'],
        'fletcher_b_correct': response.fletcher_b == expected['fletcher_b'],
    }

    # Calculate score: each field worth 0.25
    correct_count = sum(results.values())
    score = correct_count / 4.0

    passed = score >= 0.5
    detailed_result = {
        'score': score,
        'details': {
            'results': results,
            'expected': expected,
            'submitted': {
                'additive_checksum': response.additive_checksum,
                'xor_checksum': response.xor_checksum,
                'fletcher_a': response.fletcher_a,
                'fletcher_b': response.fletcher_b
            }
        }
    }
    return (passed, detailed_result, score, None)


if __name__ == "__main__":
    # Test with expected correct answers
    expected = compute_expected_values()
    print(f"Expected values: {expected}")

    test_response = Response_structure(
        additive_checksum=219,
        xor_checksum=167,
        fletcher_a=221,
        fletcher_b=89
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
