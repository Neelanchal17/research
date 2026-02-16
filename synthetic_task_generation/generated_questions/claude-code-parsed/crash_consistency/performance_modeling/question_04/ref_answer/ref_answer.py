#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 04: Journal Recovery Time

Answer Derivation:
    Formulas from code:
    - journal_content = 128 * 0.60 = 76.8 MB
    - checkpoint_data = 76.8 * 0.80 = 61.44 MB
    - journal_read_time = 76.8 / 200 * 1000 = 384 ms
    - checkpoint_write_time = 61.44 / 50 * 1000 = 1228.8 ms
    - total_recovery_time = 384 + 1229 = 1613 ms
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return "1613"

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))


if __name__ == "__main__":
    print(get_reference_answer())
