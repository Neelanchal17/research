#!/usr/bin/env python3
"""
Evaluation script for: AFS Write-Write Conflict Resolution
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for AFS write-write conflict resolution.

    Expected answers (last writer wins based on close order):
    - Schedule 011100 (O0, O1, W1, C1, W0, C0): C0 closes last, so value = 1
    - Schedule 010011 (O0, O1, W0, C0, W1, C1): C1 closes last, so value = 2
    - Schedule 001101 (O0, O1, W1, W0, C1, C0): C0 closes last, so value = 1
    """
    expected = [1, 2, 1]
    parsed = [
        response.schedule_011100_value,
        response.schedule_010011_value,
        response.schedule_001101_value
    ]

    score = 0.0
    max_score = 3.0

    for i in range(3):
        if parsed[i] == expected[i]:
            score += 1.0

    final_score = score / max_score
    passed = final_score >= 0.5
    return (passed, {"score": final_score}, final_score, None)


if __name__ == "__main__":
    test_response = Response_structure(
        schedule_011100_value=1,
        schedule_010011_value=2,
        schedule_001101_value=1
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
