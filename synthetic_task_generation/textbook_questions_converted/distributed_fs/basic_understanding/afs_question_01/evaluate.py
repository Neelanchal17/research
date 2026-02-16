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
    expected = "C"
    parsed = extract_letter(response.answer)
    score = 1.0 if parsed == expected else 0.0
    passed = score >= 0.5
    return (passed, {"score": score}, score, None)


if __name__ == "__main__":
    test_response = Response_structure(answer="C")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
