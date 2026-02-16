#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 01: Multi-Level Index Access Time

Answer Derivation:
    Formulas from code:
    - pointers_per_block = 4096 / 4 = 1024
    - direct_blocks = 12
    - single_indirect_max = 12 + 1024 = 1036
    - Block 12207 > 1036, so it's in double-indirect range
    - reads = 1 (inode) + 2 (double indirect levels) + 1 (data) = 4 reads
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
