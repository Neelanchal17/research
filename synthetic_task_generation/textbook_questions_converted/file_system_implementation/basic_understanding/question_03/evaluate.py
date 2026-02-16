#!/usr/bin/env python3
"""
Evaluation script for: File System Behavior with Limited Data Blocks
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
    Evaluate the response.

    Correct answer: B

    Analysis (1 free data block available):

    A) creat x4: Each creat needs 0 data blocks -> ALL SUCCEED

    B) creat("/file1") needs 0 blocks -> succeeds
       write("/file1") needs 1 block -> uses it, 0 left
       mkdir("/dir1") needs 1 block -> FAILS (no blocks left)

    C) creat + link x2: creat needs 0 blocks, link needs 0 blocks -> ALL SUCCEED

    D) mkdir uses 1 block, creat x2 needs 0 blocks -> ALL SUCCEED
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
