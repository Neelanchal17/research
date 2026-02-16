#!/usr/bin/env python3
"""
Evaluation script for: NFS GETATTR Analysis
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for NFS GETATTR analysis.

    File sizes: 4096, 10240, 2048, 3072, 5120, 12288, 1536, 2560
    Expected answers:
    - Total: 4096 + 10240 + 2048 + 3072 + 5120 + 12288 + 1536 + 2560 = 40960
    - Average: 40960 / 8 = 5120
    - Largest: 12288
    """
    expected = [40960, 5120, 12288]
    parsed = [
        response.total_size_bytes,
        response.average_size_bytes,
        response.largest_file_bytes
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
        total_size_bytes=40960,
        average_size_bytes=5120,
        largest_file_bytes=12288
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
