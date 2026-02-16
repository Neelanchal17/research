#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 12: Sequential vs Random Read Performance

Answer Derivation:
    Formulas from code:
    - num_blocks = 40 * 1024 / 4 = 10240 blocks
    - random_block_time = 10 + 0.04 = 10.04 ms
    - random_time = 10240 * 10.04 / 1000 = 102.8 seconds
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference answer."""
    return "100"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
