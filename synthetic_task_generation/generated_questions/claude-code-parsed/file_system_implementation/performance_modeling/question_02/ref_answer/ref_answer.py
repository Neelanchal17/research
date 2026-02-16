#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 02: Bitmap Scan Time

Answer Derivation:
    Formulas from code:
    - bits_per_block = 4096 * 8 = 32768 bits
    - bitmap_blocks = (1000000 + 32768 - 1) / 32768 = 31 blocks
    - worst_case_scan = 31 * 5 = 155 ms
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "155"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
