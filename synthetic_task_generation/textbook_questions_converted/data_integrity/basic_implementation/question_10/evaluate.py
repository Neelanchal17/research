#!/usr/bin/env python3
"""
Evaluation script for: Fletcher Checksum Implementation
Tests understanding of Fletcher checksum calculation
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def compute_fletcher(data):
    """Compute Fletcher checksum for list of byte values"""
    a, b = 0, 0
    for byte in data:
        a = (a + byte) % 255
        b = (b + a) % 255
    return a, b


def evaluate_llm_response(response: Response_structure):
    """Evaluate the response against expected values"""
    # "ABCD" = [65, 66, 67, 68]
    # After 65: a=65, b=65
    # After 66: a=131, b=196
    # After 67: a=198, b=139 (196+198=394, 394%255=139)
    # After 68: a=11 (198+68=266, 266%255=11), b=150 (139+11=150)
    expected_abcd = compute_fletcher([65, 66, 67, 68])
    expected_combined = expected_abcd[1] * 256 + expected_abcd[0]

    # "DCBA" = [68, 67, 66, 65]
    expected_dcba = compute_fletcher([68, 67, 66, 65])

    # Correct answer: C - 'a' is updated first, then new 'a' is used to update 'b'
    expected_answer = 'C'

    results = {
        'fletcher_a_abcd_correct': response.fletcher_a_abcd == expected_abcd[0],
        'fletcher_b_abcd_correct': response.fletcher_b_abcd == expected_abcd[1],
        'combined_16bit_correct': response.combined_16bit == expected_combined,
        'fletcher_a_dcba_correct': response.fletcher_a_dcba == expected_dcba[0],
        'fletcher_b_dcba_correct': response.fletcher_b_dcba == expected_dcba[1],
        'answer_correct': response.answer.upper().strip() == expected_answer,
    }

    # Calculate score
    correct_count = sum(results.values())
    score = correct_count / 6.0

    passed = score >= 0.5
    detailed_result = {
        'score': score,
        'details': {
            'results': results,
            'expected': {
                'fletcher_a_abcd': expected_abcd[0],
                'fletcher_b_abcd': expected_abcd[1],
                'combined_16bit': expected_combined,
                'fletcher_a_dcba': expected_dcba[0],
                'fletcher_b_dcba': expected_dcba[1],
                'answer': expected_answer
            },
            'submitted': {
                'fletcher_a_abcd': response.fletcher_a_abcd,
                'fletcher_b_abcd': response.fletcher_b_abcd,
                'combined_16bit': response.combined_16bit,
                'fletcher_a_dcba': response.fletcher_a_dcba,
                'fletcher_b_dcba': response.fletcher_b_dcba,
                'answer': response.answer
            }
        }
    }
    return (passed, detailed_result, score, None)


if __name__ == "__main__":
    # Test with expected correct answers
    expected_abcd = compute_fletcher([65, 66, 67, 68])
    expected_dcba = compute_fletcher([68, 67, 66, 65])

    print(f"ABCD fletcher: ({expected_abcd[0]}, {expected_abcd[1]})")
    print(f"Combined 16-bit: {expected_abcd[1] * 256 + expected_abcd[0]}")
    print(f"DCBA fletcher: ({expected_dcba[0]}, {expected_dcba[1]})")

    test_response = Response_structure(
        fletcher_a_abcd=expected_abcd[0],
        fletcher_b_abcd=expected_abcd[1],
        combined_16bit=expected_abcd[1] * 256 + expected_abcd[0],
        fletcher_a_dcba=expected_dcba[0],
        fletcher_b_dcba=expected_dcba[1],
        answer='C'
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
