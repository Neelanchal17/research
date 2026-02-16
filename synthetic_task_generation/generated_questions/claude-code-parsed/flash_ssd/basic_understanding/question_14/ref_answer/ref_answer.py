#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Basic Understanding - Question 14

Answer Derivation:
Over-provisioning (OP) = (Raw Capacity - User Capacity) / User Capacity x 100%
OP = (512 - 400) / 400 x 100%
OP = 112 / 400 x 100%
OP = 0.28 x 100%
OP = 28%

Over-provisioning reserves space for:
- Garbage collection working space
- Wear leveling
- Bad block replacement
- Write buffer space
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
