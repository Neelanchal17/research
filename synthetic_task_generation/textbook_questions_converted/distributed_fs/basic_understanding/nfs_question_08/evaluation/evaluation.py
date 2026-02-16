#!/usr/bin/env python3
"""
Evaluation script for: NFS Trace Analysis Metrics
"""

import re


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


def evaluate(response: str) -> dict:
    """
    Evaluate the response for NFS trace analysis metrics.

    Correct answer is C: Request latency distribution with long tail detection.
    Long tail latencies indicate server overload, queuing delays, or other
    performance bottlenecks. High latencies are a direct indicator of server
    stress, while the other options provide useful but less directly relevant
    information about server overload.
    """
    expected = "C"
    parsed = extract_letter(response)
    return {"score": 1.0 if parsed == expected else 0.0}


if __name__ == "__main__":
    test_response = "C"
    result = evaluate(test_response)
    print(f"Test result: {result}")
