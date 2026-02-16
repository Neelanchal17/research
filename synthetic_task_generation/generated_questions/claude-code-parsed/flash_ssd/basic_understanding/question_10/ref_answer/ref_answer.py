#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Basic Understanding - Question 10

Answer Derivation:
- Number of pages = Total capacity / Page size
- Number of pages = 1 TB / 4 KB = 1,099,511,627,776 / 4,096 = 268,435,456 pages
- Mapping table size = Number of pages x Entry size
- Mapping table size = 268,435,456 x 4 bytes = 1,073,741,824 bytes
- In MB: 1,073,741,824 / 1,048,576 = 1024 MB = 1 GB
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
