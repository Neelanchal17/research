#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 11: Extent vs Block Allocation

Answer Derivation:
    Formulas from code:
    - file_blocks = 1 * 1024 * 1024 / 4 = 262144 blocks
    - pointers_per_block = 4 * 1024 / 4 = 1024
    - indirect_blocks = (262144 + 1024 - 1) / 1024 = 256 blocks
    - metadata = 256 * 4 = 1024 KB
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "1024"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
