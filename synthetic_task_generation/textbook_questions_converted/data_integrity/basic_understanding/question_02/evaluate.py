#!/usr/bin/env python3
"""
Evaluation script for: Varying Seed for Checksums
Tests checksum calculations for data values [98, 7, 207, 102]
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def compute_expected_values():
    """Compute expected checksum values for [98, 7, 207, 102]"""
    data = [98, 7, 207, 102]
    seed = 11

    # Additive checksum: sum mod 256
    additive = (11 + sum(data)) % 256  # 169

    # XOR checksum
    xor_result = seed
    for byte in data:
        xor_result ^= byte
    # 199

    # Fletcher checksum
    a, b = 11, 0
    for byte in data:
        a = (a + byte) % 255
        b = (b + a) % 255
    # After 98: a=109, b=109
    # After 7: a=116, b=225
    # After 207: a=68, b=38
    # After 102: a=170, b=208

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
        additive_checksum=expected['additive_checksum'],
        xor_checksum=expected['xor_checksum'],
        fletcher_a=expected['fletcher_a'],
        fletcher_b=expected['fletcher_b']
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
