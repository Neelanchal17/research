#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 07: Inode Table Positioning

Answer Derivation:
    Formulas from code:
    - seek_time_original = 9 * 5 = 45 ms
    - seek_time_ffs = 0 ms (inode and data co-located)
    - seek_savings = 45 - 0 = 45 ms
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "45"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
