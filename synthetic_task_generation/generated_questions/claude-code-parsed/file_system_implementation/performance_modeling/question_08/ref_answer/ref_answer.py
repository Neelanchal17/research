#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 08: Internal Fragmentation

Answer Derivation:
    Formulas from code:
    - waste_per_file = 4 - 2.5 = 1.5 KB
    - fragmentation = 1.5 / 4 * 100 = 37.5%
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "38"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
