#!/usr/bin/env python3
"""
Evaluation script for: Same Additive Checksum, Different Data
Tests understanding of additive checksum collisions
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """Evaluate the response against expected values"""
    # Data Set A: [1, 2, 3, 4] -> (1+2+3+4) mod 256 = 10
    # Data Set B: [4, 3, 2, 1] -> (4+3+2+1) mod 256 = 10
    # They are equal!

    expected_checksum_a = 10
    expected_checksum_b = 10
    expected_are_equal = True
    expected_answer = 'B'  # Same sum regardless of order, or sums differ by 256

    results = {
        'checksum_a_correct': response.checksum_a == expected_checksum_a,
        'checksum_b_correct': response.checksum_b == expected_checksum_b,
        'are_equal_correct': response.are_equal == expected_are_equal,
        'answer_correct': response.answer.upper().strip() == expected_answer,
    }

    # Calculate score: each part worth 0.25
    correct_count = sum(results.values())
    score = correct_count / 4.0

    passed = score >= 0.5
    detailed_result = {
        'score': score,
        'details': {
            'results': results,
            'expected': {
                'checksum_a': expected_checksum_a,
                'checksum_b': expected_checksum_b,
                'are_equal': expected_are_equal,
                'answer': expected_answer
            },
            'submitted': {
                'checksum_a': response.checksum_a,
                'checksum_b': response.checksum_b,
                'are_equal': response.are_equal,
                'answer': response.answer
            }
        }
    }
    return (passed, detailed_result, score, None)


if __name__ == "__main__":
    # Test with expected correct answers
    test_response = Response_structure(
        checksum_a=10,
        checksum_b=10,
        are_equal=True,
        answer='B'
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
