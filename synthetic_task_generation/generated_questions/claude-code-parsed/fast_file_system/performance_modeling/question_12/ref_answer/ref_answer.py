#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 12: Cylinder Group Size Optimization

Answer Derivation:
    Formulas from code:
    - avg_intra_cg_cylinders = 100 / 2 = 50 cylinders
    - intra_cg_seek = 50 / 100 * 1.0 = 0.5 ms
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "0.5"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
