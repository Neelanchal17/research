#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 04: Memory-Mapped I/O vs Read/Write

Answer Derivation:
    Formulas from code:
    - read_time = 1000 * 0.5 = 500 us
    - mmap_time = 10 + 1000 * 0.1 = 110 us
    - mmap_speedup = 500 / 110 = 4.5x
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
    return Response_structure(answer=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
