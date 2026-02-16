#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 01: Cylinder Group Locality Benefit

Answer Derivation:
    Formulas from code:
    - seek_time_random = 1000 * 8 = 8000 ms
    - local_accesses = 1000 * 0.90 = 900
    - remote_accesses = 1000 - 900 = 100
    - seek_time_ffs = 900 * 1 + 100 * 8 = 900 + 800 = 1700 ms
    - seek_savings = 8000 - 1700 = 6300 ms
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "6300"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
