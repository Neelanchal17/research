#!/usr/bin/env python3
"""
Evaluation script for: AFS Client Read Value Prediction

In AFS, when a client has a file open and receives a callback (invalidation) from the server,
the file stays in cache (because refcnt > 0) but is marked as invalid. However, since the
file is still open, the client continues to use its cached copy. The read returns the stale
cached value 0, not the updated value 1.

Answer: C - C1's cache was invalidated but the read returns the stale cached value (0)

The key insight is that callbacks don't force an immediate re-fetch if the file is currently
open. The client continues with its local copy until it closes and reopens the file.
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
    expected = "C"
    parsed = extract_letter(response)
    return {"score": 1.0 if parsed == expected else 0.0}


if __name__ == "__main__":
    test_response = "C"
    result = evaluate(test_response)
    print(f"Test result: {result}")
