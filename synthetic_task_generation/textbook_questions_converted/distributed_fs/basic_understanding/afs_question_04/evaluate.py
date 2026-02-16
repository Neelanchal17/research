#!/usr/bin/env python3
"""
Evaluation script for: AFS Schedule Interleaving Analysis
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for AFS interleaving analysis.

    Expected answers:
    - Total interleavings: C(6,3) = 20
    - Interleavings where Client 1 reads 0: 10 (when c1 opens before c0 closes)
    - Interleavings where Client 1 reads 1: 10 (when c1 opens after c0 closes)
    """
    expected = {
        'total_interleavings': 20,
        'interleavings_read_0': 10,
        'interleavings_read_1': 10
    }

    score = 0.0
    max_score = 3.0

    if response.total_interleavings == expected['total_interleavings']:
        score += 1.0
    if response.interleavings_read_0 == expected['interleavings_read_0']:
        score += 1.0
    if response.interleavings_read_1 == expected['interleavings_read_1']:
        score += 1.0

    final_score = score / max_score
    passed = final_score >= 0.5
    return (passed, {"score": final_score}, final_score, None)


if __name__ == "__main__":
    test_response = Response_structure(
        total_interleavings=20,
        interleavings_read_0=10,
        interleavings_read_1=10
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
