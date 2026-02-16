#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 11: Metadata Operation Cost

Answer Derivation:
    Formulas from code:
    - stat_time = 100000 * 20 / 1000 = 2000 ms = 2 seconds
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference answer."""
    return "2"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
