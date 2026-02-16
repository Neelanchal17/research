#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 06: Write Amplification from GC

Answer Derivation:
Formulas from code:
- free_per_segment = 2 * 0.5 = 1 MB
- segments_cleaned = 100 / 1 = 100
- gc_write = 100 * 2 * 0.5 = 100 MB
- total_writes = 100 + 100 = 200 MB
- write_amplification = 200 / 100 = 2
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = 2

def get_reference_answer() -> str:
    return str(EXPECTED_ANSWER)

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(EXPECTED_ANSWER))

if __name__ == "__main__":
    print(get_reference_answer())
