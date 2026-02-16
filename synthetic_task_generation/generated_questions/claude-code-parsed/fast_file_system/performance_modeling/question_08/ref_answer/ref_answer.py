#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 08: Reserved Space Threshold

Answer Derivation:
    Formulas from code:
    - usable_space = 100 * (1.0 - 0.10) = 90 GB
    - reserved_space = 100 * 0.10 = 10 GB
    - reserved_blocks = 10 * 1024 * 1024 / 4 = 2,621,440 blocks
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "90"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
