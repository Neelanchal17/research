#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 11: 520-Byte vs Packed Checksum I/O

Answer Derivation:
    Formulas from code:
    - ops_520_format = 8
    - ops_packed_format = 8 + 1 + 1 = 10
    - overhead_ratio = 10 / 8 = 1.25x
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return "1.25"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
