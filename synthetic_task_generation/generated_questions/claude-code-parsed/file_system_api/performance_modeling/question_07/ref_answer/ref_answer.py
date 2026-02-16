#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 07: Async I/O Throughput

Answer Derivation:
    Formulas from code:
    - sync_time = 1000 * 10 = 10000 ms
    - async_batches = (1000 + 32 - 1) / 32 = 32 batches
    - async_time = 32 * 10 = 320 ms
    - speedup = 10000 / 320 = 31.25x ≈ 32x
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference answer."""
    return "32"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
