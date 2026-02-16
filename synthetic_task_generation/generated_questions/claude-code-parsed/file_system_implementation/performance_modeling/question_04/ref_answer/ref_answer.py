#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 04: Maximum File Size

Answer Derivation:
    Formulas from code:
    - pointers_per_block = 4096 / 4 = 1024
    - direct = 12 blocks
    - single_indirect = 1 * 1024 = 1024 blocks
    - double_indirect = 1 * 1024 * 1024 = 1,048,576 blocks
    - triple_indirect = 1 * 1024^3 = 1,073,741,824 blocks
    - total = 12 + 1024 + 1048576 + 1073741824 = 1,074,791,436 blocks
    - max_size = 1,074,791,436 * 4096 / (1024^4) ≈ 4 TB
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "4"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
