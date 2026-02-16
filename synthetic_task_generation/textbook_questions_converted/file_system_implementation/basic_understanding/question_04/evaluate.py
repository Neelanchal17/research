#!/usr/bin/env python3
"""
Evaluation script for: File System Behavior with Limited Inodes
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

    Correct answer: A

    Analysis (1 free inode, 7 free data blocks):

    A) TRUE - After creat("/file1") uses the only free inode:
       - mkdir("/dir1") needs 1 inode -> FAILS (no inodes left)
       - creat("/file2") needs 1 inode -> FAILS (no inodes left)

    B) FALSE - link() does NOT require a new inode
       - link() only increments the refcnt of the existing inode
       - So link("/file1", "/alias") would succeed

    C) FALSE - After creat + write:
       - creat uses 1 inode (0 left), 0 data blocks
       - write uses 0 inodes, 1 data block (6 left)
       - Still have 6 free data blocks

    D) FALSE (partially true but misleading)
       - While link() doesn't need an inode, it DOES need space in the parent directory
       - The root directory has limited space in its data block
       - "Unlimited" is incorrect; limited by directory block capacity
    """
    expected = "A"
    parsed = extract_letter(response.answer)
    score = 1.0 if parsed == expected else 0.0
    passed = score >= 0.5
    return (passed, {"score": score}, score, None)


if __name__ == "__main__":
    test_response = Response_structure(answer="A")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
