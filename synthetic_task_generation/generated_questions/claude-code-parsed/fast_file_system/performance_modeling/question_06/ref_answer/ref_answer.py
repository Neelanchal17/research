#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 06: Block Bitmap Overhead

Answer Derivation:
    Formulas from code:
    - bitmap_size_bytes = 32768 / 8 = 4096 bytes
    - bitmap_size_kb = 4096 / 1024 = 4 KB
    - cg_size_kb = 32768 * 4 = 131072 KB
    - bitmap_overhead_pct = 4 / 131072 * 100 = 0.003%
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "4096"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
