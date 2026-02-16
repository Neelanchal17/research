#!/usr/bin/env python3
"""
Evaluation script for: Comparing Checksums for Reordered Data
Tests understanding of checksum sensitivity to data ordering
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def compute_checksums(data):
    """Compute all three checksums for given data"""
    # Additive
    additive = sum(data) % 256

    # XOR
    xor_result = 0
    for byte in data:
        xor_result ^= byte

    # Fletcher
    a, b = 0, 0
    for byte in data:
        a = (a + byte) % 255
        b = (b + a) % 255

    return additive, xor_result, a, b


def evaluate_llm_response(response: Response_structure):
    """Evaluate the response against expected values"""
    # Data Set 1: [1, 2, 3, 4]
    # Additive: 10, XOR: 4
    # Fletcher: a=0,b=0 -> after 1: a=1,b=1 -> after 2: a=3,b=4 -> after 3: a=6,b=10 -> after 4: a=10,b=20
    expected_1 = compute_checksums([1, 2, 3, 4])

    # Data Set 2: [4, 3, 2, 1]
    # Additive: 10 (same), XOR: 4 (same)
    # Fletcher: a=0,b=0 -> after 4: a=4,b=4 -> after 3: a=7,b=11 -> after 2: a=9,b=20 -> after 1: a=10,b=30
    expected_2 = compute_checksums([4, 3, 2, 1])

    # Expected answer: A - Only Fletcher detects reordering
    expected_answer = 'A'

    results = {
        'additive_1_correct': response.additive_1 == expected_1[0],
        'xor_1_correct': response.xor_1 == expected_1[1],
        'fletcher_a_1_correct': response.fletcher_a_1 == expected_1[2],
        'fletcher_b_1_correct': response.fletcher_b_1 == expected_1[3],
        'additive_2_correct': response.additive_2 == expected_2[0],
        'xor_2_correct': response.xor_2 == expected_2[1],
        'fletcher_a_2_correct': response.fletcher_a_2 == expected_2[2],
        'fletcher_b_2_correct': response.fletcher_b_2 == expected_2[3],
        'answer_correct': response.answer.upper().strip() == expected_answer,
    }

    # Calculate score: 8 calculations at 0.075 each (0.6 total), answer worth 0.4
    score = 0.0
    for key, value in results.items():
        if key == 'answer_correct':
            if value:
                score += 0.4
        else:
            if value:
                score += 0.075

    passed = score >= 0.5
    detailed_result = {
        'score': score,
        'details': {
            'results': results,
            'expected': {
                'data_set_1': {
                    'additive': expected_1[0],
                    'xor': expected_1[1],
                    'fletcher_a': expected_1[2],
                    'fletcher_b': expected_1[3]
                },
                'data_set_2': {
                    'additive': expected_2[0],
                    'xor': expected_2[1],
                    'fletcher_a': expected_2[2],
                    'fletcher_b': expected_2[3]
                },
                'answer': expected_answer
            },
            'submitted': {
                'data_set_1': {
                    'additive': response.additive_1,
                    'xor': response.xor_1,
                    'fletcher_a': response.fletcher_a_1,
                    'fletcher_b': response.fletcher_b_1
                },
                'data_set_2': {
                    'additive': response.additive_2,
                    'xor': response.xor_2,
                    'fletcher_a': response.fletcher_a_2,
                    'fletcher_b': response.fletcher_b_2
                },
                'answer': response.answer
            }
        }
    }
    return (passed, detailed_result, score, None)


if __name__ == "__main__":
    # Test with expected correct answers
    expected_1 = compute_checksums([1, 2, 3, 4])
    expected_2 = compute_checksums([4, 3, 2, 1])
    print(f"Data Set 1 [1,2,3,4]: add={expected_1[0]}, xor={expected_1[1]}, fletcher=({expected_1[2]},{expected_1[3]})")
    print(f"Data Set 2 [4,3,2,1]: add={expected_2[0]}, xor={expected_2[1]}, fletcher=({expected_2[2]},{expected_2[3]})")

    test_response = Response_structure(
        additive_1=expected_1[0],
        xor_1=expected_1[1],
        fletcher_a_1=expected_1[2],
        fletcher_b_1=expected_1[3],
        additive_2=expected_2[0],
        xor_2=expected_2[1],
        fletcher_a_2=expected_2[2],
        fletcher_b_2=expected_2[3],
        answer='A'
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
