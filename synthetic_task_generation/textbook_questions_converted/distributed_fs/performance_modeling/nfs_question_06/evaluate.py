#!/usr/bin/env python3
"""
Evaluation script for: NFS Request Latency Analysis
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for NFS latency analysis.

    Expected answers:
    - Avg GETATTR: (0.5+0.8+0.6+0.4+0.7+1.2+0.5+0.9+0.6+0.8)/10 = 7.0/10 = 0.70 ms
    - Max WRITE: 12.5 ms
    - Overall avg: sum of all / 30 = (7.0 + 32.5 + 66.6) / 30 = 106.1 / 30 = 3.54 ms
    """
    # Calculate expected values
    getattr = [0.5, 0.8, 0.6, 0.4, 0.7, 1.2, 0.5, 0.9, 0.6, 0.8]
    read = [2.1, 3.5, 2.8, 4.2, 2.5, 3.1, 2.9, 5.8, 3.2, 2.4]
    write = [4.5, 6.2, 5.1, 8.3, 5.8, 7.4, 6.1, 12.5, 5.9, 4.8]

    expected = {
        'avg_getattr_ms': round(sum(getattr) / len(getattr), 2),  # 0.70
        'max_write_ms': max(write),  # 12.5
        'overall_avg_ms': round((sum(getattr) + sum(read) + sum(write)) / 30, 2)  # 3.54
    }

    score = 0.0
    max_score = 3.0

    if abs(response.avg_getattr_ms - expected['avg_getattr_ms']) <= 0.05:
        score += 1.0

    if abs(response.max_write_ms - expected['max_write_ms']) <= 0.1:
        score += 1.0

    if abs(response.overall_avg_ms - expected['overall_avg_ms']) <= 0.1:
        score += 1.0

    final_score = score / max_score
    passed = final_score >= 0.5
    return (passed, {"score": final_score}, final_score, None)


if __name__ == "__main__":
    test_response = Response_structure(
        avg_getattr_ms=0.70,
        max_write_ms=12.5,
        overall_avg_ms=3.54
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
