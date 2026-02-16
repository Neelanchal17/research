#!/usr/bin/env python3
"""
Evaluation script for: NFS Operation Type Analysis
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for NFS operation type analysis.

    Expected answers:
    - Total operations: 847 + 156 + 423 + 89 + 12 + 8 + 34 = 1569
    - Read-to-write ratio: 847 / 156 = 5.4 (rounded to 1 decimal)
    - Is read-heavy: 1 (Yes, READ operations dominate)
    """
    expected = {
        'total_operations': 1569,
        'read_write_ratio': 5.4,
        'is_read_heavy': 1
    }

    score = 0.0
    max_score = 3.0

    if response.total_operations == expected['total_operations']:
        score += 1.0

    # Allow some tolerance for rounding
    if abs(response.read_write_ratio - expected['read_write_ratio']) < 0.2:
        score += 1.0

    if response.is_read_heavy == expected['is_read_heavy']:
        score += 1.0

    final_score = score / max_score
    passed = final_score >= 0.5
    return (passed, {"score": final_score}, final_score, None)


if __name__ == "__main__":
    test_response = Response_structure(
        total_operations=1569,
        read_write_ratio=5.4,
        is_read_heavy=1
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
