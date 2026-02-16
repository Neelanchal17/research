#!/usr/bin/env python3
"""
Evaluation script for: Block Checksum Tools
Tests understanding of per-block checksum implementation
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """Evaluate the response against expected values"""
    # 40KB / 4KB per block = 10 blocks
    expected_num_blocks = 10

    # XOR: 1 byte per block * 10 blocks = 10 bytes
    expected_xor_bytes = 10

    # CRC-32: 4 bytes per block * 10 blocks = 40 bytes
    expected_crc32_bytes = 40

    # 1 block out of 10 = 10% of data
    expected_percentage = 10.0

    # Answer B: Per-block checksums can identify which specific block is corrupted
    expected_answer = 'B'

    # Allow small tolerance for percentage
    percentage_correct = abs(response.corruption_percentage - expected_percentage) < 0.5

    results = {
        'num_blocks_correct': response.num_blocks == expected_num_blocks,
        'xor_bytes_correct': response.xor_checksum_bytes == expected_xor_bytes,
        'crc32_bytes_correct': response.crc32_checksum_bytes == expected_crc32_bytes,
        'percentage_correct': percentage_correct,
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
                'num_blocks': expected_num_blocks,
                'xor_checksum_bytes': expected_xor_bytes,
                'crc32_checksum_bytes': expected_crc32_bytes,
                'corruption_percentage': expected_percentage,
                'answer': expected_answer
            },
            'submitted': {
                'num_blocks': response.num_blocks,
                'xor_checksum_bytes': response.xor_checksum_bytes,
                'crc32_checksum_bytes': response.crc32_checksum_bytes,
                'corruption_percentage': response.corruption_percentage,
                'answer': response.answer
            }
        }
    }
    return (passed, detailed_result, score, None)


if __name__ == "__main__":
    # Test with expected correct answers
    test_response = Response_structure(
        num_blocks=10,
        xor_checksum_bytes=10,
        crc32_checksum_bytes=40,
        corruption_percentage=10.0,
        answer='B'
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
