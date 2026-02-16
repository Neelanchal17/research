#!/usr/bin/env python3
"""
Evaluation script for: NFS Access Pattern Analysis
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
    Evaluate the response for NFS access pattern analysis.

    Correct answer is A: Sequential access.
    The operations show offsets 0x0000, 0x2000, 0x4000, 0x6000 with count 0x2000.
    Each offset increases by exactly the count (0x2000 = 8192 bytes), indicating
    pure sequential access.
    """
    expected = "A"
    parsed = extract_letter(response)
    return {"score": 1.0 if parsed == expected else 0.0}


if __name__ == "__main__":
    test_response = "A"
    result = evaluate(test_response)
    print(f"Test result: {result}")
