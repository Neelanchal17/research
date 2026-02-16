#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 03: Directory Search Time

Answer Derivation:
    Formulas from code:
    - entries_per_block = 4096 / 28 = 146 entries
    - directory_blocks = (1000 + 146 - 1) / 146 = 7 blocks
    - avg_lookup = (7 / 2 + 0.5) * 8 = 4 * 8 = 32 ms (or 3.5 * 8 = 28 ms)
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "28"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
