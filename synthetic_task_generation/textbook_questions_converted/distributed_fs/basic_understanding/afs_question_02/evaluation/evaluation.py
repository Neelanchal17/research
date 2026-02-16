#!/usr/bin/env python3
"""
Evaluation script for: AFS Callback Mechanism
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
    Evaluate the response for AFS callback mechanism question.

    Correct answer is C: Callbacks occur when a client closes a modified file
    and flushes it to the server, AND other clients have that file cached.
    This is AFS's close-to-open consistency model.
    """
    expected = "C"
    parsed = extract_letter(response)
    return {"score": 1.0 if parsed == expected else 0.0}


if __name__ == "__main__":
    test_response = "C"
    result = evaluate(test_response)
    print(f"Test result: {result}")
