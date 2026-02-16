#!/usr/bin/env python3
"""
Evaluation script for: Same Additive and XOR Checksum
Tests understanding of when additive and XOR checksums produce the same value
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """Evaluate the response against expected values"""
    # Expected answer: B - They are equal when there is exactly one non-zero byte
    # For [4, 0, 0, 0]:
    # Additive: 4 mod 256 = 4
    # XOR: 4 ^ 0 ^ 0 ^ 0 = 4
    # They are equal!

    expected_answer = 'B'
    expected_additive = 4
    expected_xor = 4

    results = {
        'answer_correct': response.answer.upper().strip() == expected_answer,
        'additive_correct': response.additive_checksum == expected_additive,
        'xor_correct': response.xor_checksum == expected_xor,
    }

    # Calculate score: answer worth 0.5, calculations worth 0.25 each
    score = 0.0
    if results['answer_correct']:
        score += 0.5
    if results['additive_correct']:
        score += 0.25
    if results['xor_correct']:
        score += 0.25

    passed = score >= 0.5
    detailed_result = {
        'score': score,
        'details': {
            'results': results,
            'expected': {
                'answer': expected_answer,
                'additive_checksum': expected_additive,
                'xor_checksum': expected_xor
            },
            'submitted': {
                'answer': response.answer,
                'additive_checksum': response.additive_checksum,
                'xor_checksum': response.xor_checksum
            }
        }
    }
    return (passed, detailed_result, score, None)


if __name__ == "__main__":
    # Test with expected correct answers
    test_response = Response_structure(
        answer='B',
        additive_checksum=4,
        xor_checksum=4
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
