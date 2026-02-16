#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Basic Understanding - Question 04

Answer Derivation:
- Total pages = 4 banks x 2 planes x 1024 blocks x 256 pages = 2,097,152 pages
- Total capacity = 2,097,152 pages x 4 KB/page = 8,388,608 KB
- In GB: 8,388,608 KB / 1,048,576 = 8 GB

Step-by-step:
- 4 x 2 = 8 planes total
- 8 x 1024 = 8192 blocks total
- 8192 x 256 = 2,097,152 pages total
- 2,097,152 x 4 KB = 8,388,608 KB = 8 GB
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "A"

def get_reference_answer() -> str:
    return f"Answer: {EXPECTED_ANSWER}"

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)

if __name__ == "__main__":
    print(get_reference_answer())
