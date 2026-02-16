#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 05: Inode Table Size

Answer Derivation:
    Formulas from code:
    - inode_space = 100 * 1024^3 * 0.10 = 10,737,418,240 bytes
    - max_inodes = 10,737,418,240 / 256 = 41,943,040 ≈ 42 million
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "42"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
