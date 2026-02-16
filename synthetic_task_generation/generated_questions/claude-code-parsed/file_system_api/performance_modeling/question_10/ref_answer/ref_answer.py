#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 10: Sparse File Efficiency

Answer Derivation:
    Formulas from code:
    - dense_blocks = 1 * 1024 * 1024 / 4 = 262144 blocks
    - dense_create_time = 262144 * 10 = 2621440 us = 2.62 seconds
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference answer."""
    return "3"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
