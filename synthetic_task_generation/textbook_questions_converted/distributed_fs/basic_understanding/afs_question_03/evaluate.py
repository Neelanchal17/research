#!/usr/bin/env python3
"""
Evaluation script for: AFS Cache State Transitions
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
    Evaluate the response for AFS cache state question.

    Correct answer is B: v=1, d=0, r=0
    After close, the dirty data is flushed to server (d becomes 0),
    the reference count is decremented (r becomes 0),
    and the cache remains valid (v=1) since no callback was received.
    """
    expected = "B"
    parsed = extract_letter(response.answer)
    score = 1.0 if parsed == expected else 0.0
    passed = score >= 0.5
    return (passed, {"score": score}, score, None)


if __name__ == "__main__":
    test_response = Response_structure(answer="B")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
