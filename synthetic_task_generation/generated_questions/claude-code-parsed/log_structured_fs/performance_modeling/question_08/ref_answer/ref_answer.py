#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 08: Hot/Cold Segment Cleaning Efficiency

Answer Derivation:
Formulas from code:
- read = 10 + 5 = 15 ms
- write_data = 1.0 * 0.3 = 0.3 MB
- write = 0.3 * 10 + 5 = 8 ms
- hot_clean_cost = 15 + 8 = 23 ms
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = 23

def get_reference_answer() -> str:
    return str(EXPECTED_ANSWER)

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(EXPECTED_ANSWER))

if __name__ == "__main__":
    print(get_reference_answer())
