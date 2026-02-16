#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 03: fsync Impact on Write Performance

Answer Derivation:
    Formulas from code:
    - time_fsync_per_write = 10000 * (0.01 + 5.0) = 50100 ms
    - write_time = 10000 * 0.01 = 100 ms
    - num_fsyncs = 10000 / 100 = 100
    - fsync_time = 100 * 5.0 = 500 ms
    - time_batched = 100 + 500 = 600 ms
    - speedup = 50100 / 600 = 83.5x
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference answer."""
    return "83"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
