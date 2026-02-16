#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 05: Directory Spread Effectiveness

Answer Derivation:
    Formulas from code:
    - dirs_per_cg = 24 / 8 = 3 directories per cylinder group
    - remainder = 24 % 8 = 0
    - std_deviation = 0 (perfect balance)
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "3"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
