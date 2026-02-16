#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 01: Journaling Write Amplification

Answer Derivation:
    Formulas from code:
    - user_data = 1 * 4KB = 4KB
    - journal_bytes = 1KB + 4KB + 8KB + 1KB = 14KB
    - checkpoint_bytes = (1 + 2) * 4KB = 12KB
    - data_journaling_bytes = 14KB + 12KB = 26KB
    - write_amplification = 26KB / 4KB = 6.5
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return "6.5"

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))


if __name__ == "__main__":
    print(get_reference_answer())
