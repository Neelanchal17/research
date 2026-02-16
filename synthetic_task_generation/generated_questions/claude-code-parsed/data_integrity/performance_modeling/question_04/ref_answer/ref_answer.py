#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 04: LSE Probability During RAID Rebuild

Answer Derivation:
    Formulas from code:
    - bits_per_disk = 8 * 8e12 = 64e12 bits
    - lse_prob_per_disk = 64e12 * 1e-14 = 0.00064
    - rebuild_lse_prob = 0.00064 * 4 = 0.00256
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return "0.00256"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
