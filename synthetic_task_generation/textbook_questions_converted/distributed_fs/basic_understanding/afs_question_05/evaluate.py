#!/usr/bin/env python3
"""
Evaluation script for: AFS Specific Schedule Analysis
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for AFS schedule analysis.

    Expected answers:
    - Schedule 010101: Client 1 reads 0 (C1 opens before C0 closes)
    - Schedule 000111: Client 1 reads 1 (C0 completes entirely first, C1 opens after)
    - Schedule 111000: Client 1 reads 0 (C1 completes entirely before C0 even writes)
    """
    expected = [0, 1, 0]
    parsed = [
        response.schedule_010101_value,
        response.schedule_000111_value,
        response.schedule_111000_value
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
        schedule_010101_value=0,
        schedule_000111_value=1,
        schedule_111000_value=0
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
