#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 04: Segment Cleaning Cost-Benefit

Answer Derivation:
Formulas from code:
- read_time = 1 / 100 * 1000 = 10 ms
- write_time = 0.25 * 1 / 100 * 1000 = 2.5 ms
- clean_cost = 10 + 2.5 + 2 * 10 = 32.5 ms
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = 33

def get_reference_answer() -> str:
    return str(EXPECTED_ANSWER)

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(EXPECTED_ANSWER))

if __name__ == "__main__":
    print(get_reference_answer())
