#!/usr/bin/env python3
"""
Evaluation script for: NFS Client Traffic Matrix Analysis
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for NFS client traffic matrix analysis.

    Expected answers:
    - Client B percent: 641 / 1426 * 100 = 44.95% = 45.0%
    - Top 2 percent: (490 + 641) / 1426 * 100 = 79.3%
    - Is skewed: 1 (yes, 79.3% > 70%)
    """
    expected = {
        'client_b_percent': 45.0,
        'top2_percent': 79.3,
        'is_skewed': 1
    }

    score = 0.0
    max_score = 3.0

    if abs(response.client_b_percent - expected['client_b_percent']) <= 0.5:
        score += 1.0

    if abs(response.top2_percent - expected['top2_percent']) <= 0.5:
        score += 1.0

    if response.is_skewed == expected['is_skewed']:
        score += 1.0

    final_score = score / max_score
    passed = final_score >= 0.5
    return (passed, {"score": final_score}, final_score, None)


if __name__ == "__main__":
    test_response = Response_structure(
        client_b_percent=45.0,
        top2_percent=79.3,
        is_skewed=1
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
