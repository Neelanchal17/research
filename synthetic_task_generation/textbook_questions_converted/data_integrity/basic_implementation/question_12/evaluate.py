#!/usr/bin/env python3
"""
Evaluation script for: 16-bit CRC Understanding
Tests understanding of CRC-16 properties
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """Evaluate the response against expected values"""
    # CRC-16 has 2^16 = 65536 unique values
    expected_unique_values = 65536

    # Lookup table has 256 entries (one per byte value)
    expected_table_entries = 256

    # CRC-16 needs 2 bytes (16 bits / 8 bits per byte)
    expected_bytes = 2

    # Answer B: CRC-16 detects all single-bit, double-bit, and odd-number-of-bit errors
    expected_answer = 'B'

    results = {
        'unique_values_correct': response.unique_values == expected_unique_values,
        'table_entries_correct': response.table_entries == expected_table_entries,
        'bytes_to_store_correct': response.bytes_to_store == expected_bytes,
        'answer_correct': response.answer.upper().strip() == expected_answer,
    }

    # Calculate score
    correct_count = sum(results.values())
    score = correct_count / 4.0

    passed = score >= 0.5
    detailed_result = {
        'score': score,
        'details': {
            'results': results,
            'expected': {
                'unique_values': expected_unique_values,
                'table_entries': expected_table_entries,
                'bytes_to_store': expected_bytes,
                'answer': expected_answer
            },
            'submitted': {
                'unique_values': response.unique_values,
                'table_entries': response.table_entries,
                'bytes_to_store': response.bytes_to_store,
                'answer': response.answer
            }
        }
    }
    return (passed, detailed_result, score, None)


if __name__ == "__main__":
    # Test with expected correct answers
    test_response = Response_structure(
        unique_values=65536,
        table_entries=256,
        bytes_to_store=2,
        answer='B'
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
