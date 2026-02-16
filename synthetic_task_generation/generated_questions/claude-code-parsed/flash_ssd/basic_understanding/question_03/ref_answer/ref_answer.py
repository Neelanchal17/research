#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Basic Understanding - Question 03

Answer Derivation:
The three fundamental flash operations are:
- Read: Read data from a flash page
- Erase: Reset all bits in a block to 1 (can only be done at block granularity)
- Program: Change bits from 1 to 0 (write data to a page)
Note: "Write" in flash context is called "Program", and erase operates on blocks, not pages.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "B"

def get_reference_answer() -> str:
    return f"Answer: {EXPECTED_ANSWER}"

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)

if __name__ == "__main__":
    print(get_reference_answer())
