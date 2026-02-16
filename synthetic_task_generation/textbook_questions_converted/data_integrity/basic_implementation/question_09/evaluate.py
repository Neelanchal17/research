#!/usr/bin/env python3
"""
Evaluation script for: XOR Checksum Implementation
Tests understanding of XOR checksum calculation
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def compute_xor_checksum(data):
    """Compute XOR checksum for list of byte values"""
    checksum = 0
    for byte in data:
        checksum ^= byte
    return checksum


def evaluate_llm_response(response: Response_structure):
    """Evaluate the response against expected values"""
    # "ABCD" = [65, 66, 67, 68]
    # 65 ^ 66 = 3, 3 ^ 67 = 64, 64 ^ 68 = 2
    expected_abcd = compute_xor_checksum([65, 66, 67, 68])

    # "ABCE" = [65, 66, 67, 69]
    # 65 ^ 66 = 3, 3 ^ 67 = 64, 64 ^ 69 = 5
    expected_abce = compute_xor_checksum([65, 66, 67, 69])

    # "AABB" = [65, 65, 66, 66]
    # 65 ^ 65 = 0, 0 ^ 66 = 66, 66 ^ 66 = 0
    expected_aabb = compute_xor_checksum([65, 65, 66, 66])

    # Correct answer: B - "rb" (read binary mode)
    expected_answer = 'B'

    results = {
        'checksum_abcd_correct': response.checksum_abcd == expected_abcd,
        'checksum_abce_correct': response.checksum_abce == expected_abce,
        'checksum_aabb_correct': response.checksum_aabb == expected_aabb,
        'answer_correct': response.answer.upper().strip() == expected_answer,
    }

    # Calculate score
    score = 0.0
    for key, value in results.items():
        if value:
            score += 0.25

    passed = score >= 0.5
    detailed_result = {
        'score': score,
        'details': {
            'results': results,
            'expected': {
                'checksum_abcd': expected_abcd,
                'checksum_abce': expected_abce,
                'checksum_aabb': expected_aabb,
                'answer': expected_answer
            },
            'submitted': {
                'checksum_abcd': response.checksum_abcd,
                'checksum_abce': response.checksum_abce,
                'checksum_aabb': response.checksum_aabb,
                'answer': response.answer
            }
        }
    }
    return (passed, detailed_result, score, None)


if __name__ == "__main__":
    # Test with expected correct answers
    expected_abcd = compute_xor_checksum([65, 66, 67, 68])
    expected_abce = compute_xor_checksum([65, 66, 67, 69])
    expected_aabb = compute_xor_checksum([65, 65, 66, 66])

    print(f"ABCD checksum: {expected_abcd}")
    print(f"ABCE checksum: {expected_abce}")
    print(f"AABB checksum: {expected_aabb}")

    test_response = Response_structure(
        checksum_abcd=expected_abcd,
        checksum_abce=expected_abce,
        checksum_aabb=expected_aabb,
        answer='B'
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
