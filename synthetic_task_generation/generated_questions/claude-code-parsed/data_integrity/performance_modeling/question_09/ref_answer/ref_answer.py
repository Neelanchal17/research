#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 09: Copy-and-Checksum Optimization

Answer Derivation:
    Formulas from code:
    - copy_time = 4.0 / 50.0 = 0.08 s
    - checksum_time = 4.0 / 5.0 = 0.8 s
    - separate_time = (0.08 + 0.8) * 1000 = 880 ms
    - combined_time = 4.0 / 8.0 * 1000 = 500 ms
    - speedup_ratio = 880 / 500 = 1.76x
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return "1.76"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
