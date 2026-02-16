#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Basic Understanding - Question 06

Answer Derivation:
- Usable capacity with 20% OP: 1 TB (host sees 1 TB, actual flash is ~1.2 TB)
- Total bytes writable to flash = Capacity x P/E cycles = 1 TB x 3000 = 3000 TB
- With WA of 2.0: Host writes = Flash writes / WA = 3000 TB / 2.0 = 1500 TB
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
