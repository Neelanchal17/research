#!/usr/bin/env python3
"""
Evaluation script for: NFS Request Retry Detection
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
    Evaluate the response for NFS request retry detection.

    Correct answer is C: XID 0x1236 (WRITE request) shows evidence of retry.
    In the trace, XID 0x1236 appears in two client requests (at 0.300 and 0.500)
    before a single reply, indicating the client retried the WRITE operation.
    """
    expected = "C"
    parsed = extract_letter(response)
    return {"score": 1.0 if parsed == expected else 0.0}


if __name__ == "__main__":
    test_response = "C"
    result = evaluate(test_response)
    print(f"Test result: {result}")
