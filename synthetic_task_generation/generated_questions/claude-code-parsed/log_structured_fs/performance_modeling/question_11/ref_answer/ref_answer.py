#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 11: Segment Size Optimization

Answer Derivation:
Formulas from code:
- r_t = 200 * 0.008 = 1.6
- min_segment = 0.95 * 1.6 / 0.05 = 30.4 MB
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = 30

def get_reference_answer() -> str:
    return str(EXPECTED_ANSWER)

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(EXPECTED_ANSWER))

if __name__ == "__main__":
    print(get_reference_answer())
