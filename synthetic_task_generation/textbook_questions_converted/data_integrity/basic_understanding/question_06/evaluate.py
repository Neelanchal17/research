#!/usr/bin/env python3
"""
Evaluation script for: Same XOR Checksum, Different Data
Tests understanding of XOR checksum collisions
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """Evaluate the response against expected values"""
    # Data Set A: [1, 2, 3, 4] -> 1^2^3^4 = 4
    # Data Set B: [4, 3, 2, 1] -> 4^3^2^1 = 4 (XOR is commutative)
    # Data Set C: [0, 0, 0, 5] -> 0^0^0^5 = 5
    # Data Set D: [1, 1, 0, 5] -> 1^1^0^5 = 5 (1^1=0)

    expected_xor_a = 4  # 1^2=3, 3^3=0, 0^4=4
    expected_xor_b = 4  # XOR is commutative
    expected_xor_c = 5
    expected_xor_d = 5  # 1^1=0, 0^0=0, 0^5=5

    # A and B have same checksum (4), C and D have same checksum (5)
    expected_answer = 'A'  # Data Set A and Data Set B

    results = {
        'xor_a_correct': response.xor_a == expected_xor_a,
        'xor_b_correct': response.xor_b == expected_xor_b,
        'xor_c_correct': response.xor_c == expected_xor_c,
        'xor_d_correct': response.xor_d == expected_xor_d,
        'answer_correct': response.answer.upper().strip() == expected_answer,
    }

    # Calculate score: each calculation worth 0.15, answer worth 0.4
    score = 0.0
    if results['xor_a_correct']:
        score += 0.15
    if results['xor_b_correct']:
        score += 0.15
    if results['xor_c_correct']:
        score += 0.15
    if results['xor_d_correct']:
        score += 0.15
    if results['answer_correct']:
        score += 0.4

    passed = score >= 0.5
    detailed_result = {
        'score': score,
        'details': {
            'results': results,
            'expected': {
                'xor_a': expected_xor_a,
                'xor_b': expected_xor_b,
                'xor_c': expected_xor_c,
                'xor_d': expected_xor_d,
                'answer': expected_answer
            },
            'submitted': {
                'xor_a': response.xor_a,
                'xor_b': response.xor_b,
                'xor_c': response.xor_c,
                'xor_d': response.xor_d,
                'answer': response.answer
            }
        }
    }
    return (passed, detailed_result, score, None)


if __name__ == "__main__":
    # Test with expected correct answers
    test_response = Response_structure(
        xor_a=4,
        xor_b=4,
        xor_c=5,
        xor_d=5,
        answer='A'
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
