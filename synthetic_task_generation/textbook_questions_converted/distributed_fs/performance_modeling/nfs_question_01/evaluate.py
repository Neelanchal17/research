#!/usr/bin/env python3
"""
Evaluation script for: NFS Trace Timestamp Analysis
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for NFS timestamp analysis.

    Expected answers:
    - Duration: 1034787601.433721 - 1034787600.773984 = 0.659737 seconds = 660 ms (rounded)
    - Ops/sec: 1569 / 0.659737 = 2378 ops/sec (rounded)
    - Year: Unix timestamp 1034787600 = October 16, 2002
    """
    expected = {
        'duration_ms': 660,
        'ops_per_second': 2378,
        'year': 2002
    }

    score = 0.0
    max_score = 3.0

    # Allow some tolerance for rounding
    if abs(response.duration_ms - expected['duration_ms']) <= 5:
        score += 1.0

    if abs(response.ops_per_second - expected['ops_per_second']) <= 50:
        score += 1.0

    if response.year == expected['year']:
        score += 1.0

    final_score = score / max_score
    passed = final_score >= 0.5
    return (passed, {"score": final_score}, final_score, None)


if __name__ == "__main__":
    test_response = Response_structure(
        duration_ms=660,
        ops_per_second=2378,
        year=2002
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
