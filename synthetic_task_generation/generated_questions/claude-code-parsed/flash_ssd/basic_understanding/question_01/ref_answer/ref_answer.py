#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Basic Understanding - Question 01

Answer Derivation:
- SLC stores 1 bit per cell (2 voltage levels) - highest endurance, lowest density
- MLC stores 2 bits per cell (4 voltage levels) - medium endurance and density
- TLC stores 3 bits per cell (8 voltage levels) - lower endurance, higher density
- QLC stores 4 bits per cell (16 voltage levels) - lowest endurance, highest density
- The question specifically asks for 3 bits per cell, which is TLC
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "C"

def get_reference_answer() -> str:
    return f"Answer: {EXPECTED_ANSWER}"

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)

if __name__ == "__main__":
    print(get_reference_answer())
