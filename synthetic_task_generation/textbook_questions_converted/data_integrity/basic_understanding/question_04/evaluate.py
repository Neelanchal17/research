#!/usr/bin/env python3
"""
Evaluation script for: Different Additive and XOR Checksum
Tests understanding of why additive and XOR checksums differ
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """Evaluate the response against expected values"""
    # For [1, 2, 3, 4]:
    # Additive: (1 + 2 + 3 + 4) mod 256 = 10
    # XOR: 1 ^ 2 ^ 3 ^ 4 = 4

    expected_additive = 10
    expected_xor = 4
    expected_answer = 'A'  # XOR has no carry, addition has carry

    results = {
        'additive_correct': response.additive_checksum == expected_additive,
        'xor_correct': response.xor_checksum == expected_xor,
        'answer_correct': response.answer.upper().strip() == expected_answer,
    }

    # Calculate score: calculations worth 0.25 each, answer worth 0.5
    score = 0.0
    if results['additive_correct']:
        score += 0.25
    if results['xor_correct']:
        score += 0.25
    if results['answer_correct']:
        score += 0.5

    passed = score >= 0.5
    detailed_result = {
        'score': score,
        'details': {
            'results': results,
            'expected': {
                'additive_checksum': expected_additive,
                'xor_checksum': expected_xor,
                'answer': expected_answer
            },
            'submitted': {
                'additive_checksum': response.additive_checksum,
                'xor_checksum': response.xor_checksum,
                'answer': response.answer
            }
        }
    }
    return (passed, detailed_result, score, None)


if __name__ == "__main__":
    # Test with expected correct answers
    test_response = Response_structure(
        additive_checksum=10,
        xor_checksum=4,
        answer='A'
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
