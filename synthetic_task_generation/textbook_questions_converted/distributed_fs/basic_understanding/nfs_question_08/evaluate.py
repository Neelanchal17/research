#!/usr/bin/env python3
"""
Evaluation script for: NFS Trace Analysis Metrics
"""

import sys
import os
import re

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


def extract_letter(response: str) -> str:
    """Extract a single letter answer (A, B, C, or D) from response."""
    response = response.strip().upper()
    if response in ['A', 'B', 'C', 'D']:
        return response
    patterns = [
        r'answer[:\s]+([A-D])',
        r'\b([A-D])\)',
        r'\b([A-D])\b'
    ]
    for pattern in patterns:
        match = re.search(pattern, response, re.IGNORECASE)
        if match:
            return match.group(1).upper()
    return ''


def evaluate_llm_response(response: Response_structure):
    """
    Evaluate the response for NFS trace analysis metrics.

    Correct answer is C: Request latency distribution with long tail detection.
    Long tail latencies indicate server overload, queuing delays, or other
    performance bottlenecks. High latencies are a direct indicator of server
    stress, while the other options provide useful but less directly relevant
    information about server overload.
    """
    expected = "C"
    parsed = extract_letter(response.answer)
    score = 1.0 if parsed == expected else 0.0
    passed = score >= 0.5
    return (passed, {"score": score}, score, None)


if __name__ == "__main__":
    test_response = Response_structure(answer="C")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
