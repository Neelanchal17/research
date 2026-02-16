#!/usr/bin/env python3
"""
Reference answer for: XOR Parity Fundamentals

Answer Derivation:
XOR parity is computed by XORing all data blocks together:
P = D0 XOR D1 XOR D2 XOR D3
P = 0101 XOR 1100 XOR 0110 XOR 1001

Step by step:
- 0101 XOR 1100 = 1001
- 1001 XOR 0110 = 1111
- 1111 XOR 1001 = 0110

Therefore P = 0110, which is answer A.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "A"

def get_reference_answer() -> str:
    """Return the reference answer."""
    return EXPECTED_ANSWER

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)

if __name__ == "__main__":
    print(f"Answer: {get_reference_answer()}")
