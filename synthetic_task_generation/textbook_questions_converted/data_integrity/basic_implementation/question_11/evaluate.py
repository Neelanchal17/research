#!/usr/bin/env python3
"""
Evaluation script for: Checksum Performance Comparison
Tests understanding of checksum performance characteristics
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """Evaluate the response against expected values"""
    # Fletcher takes ~1.5x longer than XOR
    # If XOR takes 1.0s, Fletcher takes ~1.5s
    expected_fletcher_time = 1.5

    # 100MB = 100 * 1024 KB = 102400 KB
    # 102400 KB / 4 KB per block = 25600 blocks
    expected_num_blocks = 25600

    # XOR 8-bit: 2^8 = 256 possible values
    expected_xor_values = 256

    # Fletcher (a,b) where both are 0-254: 255 * 255 = 65025 possible pairs
    expected_fletcher_values = 65025

    # Answer C: XOR is faster, Fletcher has better detection
    expected_answer = 'C'

    # Allow some tolerance for the time calculation
    time_correct = abs(response.fletcher_time_seconds - expected_fletcher_time) < 0.3

    results = {
        'fletcher_time_correct': time_correct,
        'num_blocks_correct': response.num_blocks == expected_num_blocks,
        'xor_values_correct': response.xor_possible_values == expected_xor_values,
        'fletcher_values_correct': response.fletcher_possible_values == expected_fletcher_values,
        'answer_correct': response.answer.upper().strip() == expected_answer,
    }

    # Calculate score
    correct_count = sum(results.values())
    score = correct_count / 5.0

    passed = score >= 0.5
    detailed_result = {
        'score': score,
        'details': {
            'results': results,
            'expected': {
                'fletcher_time_seconds': expected_fletcher_time,
                'num_blocks': expected_num_blocks,
                'xor_possible_values': expected_xor_values,
                'fletcher_possible_values': expected_fletcher_values,
                'answer': expected_answer
            },
            'submitted': {
                'fletcher_time_seconds': response.fletcher_time_seconds,
                'num_blocks': response.num_blocks,
                'xor_possible_values': response.xor_possible_values,
                'fletcher_possible_values': response.fletcher_possible_values,
                'answer': response.answer
            }
        }
    }
    return (passed, detailed_result, score, None)


if __name__ == "__main__":
    # Test with expected correct answers
    test_response = Response_structure(
        fletcher_time_seconds=1.5,
        num_blocks=25600,
        xor_possible_values=256,
        fletcher_possible_values=65025,
        answer='C'
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
