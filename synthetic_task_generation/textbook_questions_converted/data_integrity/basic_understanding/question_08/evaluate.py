#!/usr/bin/env python3
"""
Evaluation script for: Fletcher Checksum Collision
Tests understanding of Fletcher checksum collisions due to mod 255
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def compute_fletcher(data):
    """Compute Fletcher checksum for given data"""
    a, b = 0, 0
    for byte in data:
        a = (a + byte) % 255
        b = (b + a) % 255
    return a, b


def evaluate_llm_response(response: Response_structure):
    """Evaluate the response against expected values"""
    # Data Set A: [0, 1, 2, 3]
    # a=0,b=0 -> after 0: a=0,b=0 -> after 1: a=1,b=1 -> after 2: a=3,b=4 -> after 3: a=6,b=10
    expected_1 = compute_fletcher([0, 1, 2, 3])

    # Data Set B: [255, 1, 2, 3]
    # a=0,b=0 -> after 255: a=0 (255%255),b=0 -> after 1: a=1,b=1 -> after 2: a=3,b=4 -> after 3: a=6,b=10
    expected_2 = compute_fletcher([255, 1, 2, 3])

    # They should be equal because 255 mod 255 = 0
    expected_are_equal = True
    expected_answer = 'A'  # Because 255 mod 255 = 0

    results = {
        'fletcher_a_1_correct': response.fletcher_a_1 == expected_1[0],
        'fletcher_b_1_correct': response.fletcher_b_1 == expected_1[1],
        'fletcher_a_2_correct': response.fletcher_a_2 == expected_2[0],
        'fletcher_b_2_correct': response.fletcher_b_2 == expected_2[1],
        'are_equal_correct': response.are_equal == expected_are_equal,
        'answer_correct': response.answer.upper().strip() == expected_answer,
    }

    # Calculate score
    score = 0.0
    for key, value in results.items():
        if key == 'answer_correct':
            if value:
                score += 0.3
        elif key == 'are_equal_correct':
            if value:
                score += 0.2
        else:
            if value:
                score += 0.125

    passed = score >= 0.5
    detailed_result = {
        'score': score,
        'details': {
            'results': results,
            'expected': {
                'data_set_a': {'fletcher_a': expected_1[0], 'fletcher_b': expected_1[1]},
                'data_set_b': {'fletcher_a': expected_2[0], 'fletcher_b': expected_2[1]},
                'are_equal': expected_are_equal,
                'answer': expected_answer
            },
            'submitted': {
                'data_set_a': {'fletcher_a': response.fletcher_a_1, 'fletcher_b': response.fletcher_b_1},
                'data_set_b': {'fletcher_a': response.fletcher_a_2, 'fletcher_b': response.fletcher_b_2},
                'are_equal': response.are_equal,
                'answer': response.answer
            }
        }
    }
    return (passed, detailed_result, score, None)


if __name__ == "__main__":
    # Test with expected correct answers
    expected_1 = compute_fletcher([0, 1, 2, 3])
    expected_2 = compute_fletcher([255, 1, 2, 3])
    print(f"Data Set A [0,1,2,3]: fletcher=({expected_1[0]},{expected_1[1]})")
    print(f"Data Set B [255,1,2,3]: fletcher=({expected_2[0]},{expected_2[1]})")

    test_response = Response_structure(
        fletcher_a_1=expected_1[0],
        fletcher_b_1=expected_1[1],
        fletcher_a_2=expected_2[0],
        fletcher_b_2=expected_2[1],
        are_equal=True,
        answer='A'
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
