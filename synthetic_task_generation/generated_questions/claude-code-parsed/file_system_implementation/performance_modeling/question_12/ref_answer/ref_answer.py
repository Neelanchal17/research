#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 12: File Read Performance

Answer Derivation:
    Formulas from code:
    - file_blocks = (100 + 4 - 1) / 4 = 25 blocks
    - direct_blocks = 12 (since 25 > 12)
    - indirect_blocks = 25 - 12 = 13 blocks
    - indirect_reads_needed = 1
    - total_time = 5 (inode) + 12*2 (direct) + 5 (indirect block) + 13*2 (indirect data)
    - total_time = 5 + 24 + 5 + 26 = 60 ms
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "60"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
