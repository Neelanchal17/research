#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 06: Space Overhead

Answer Derivation:
    Formulas from code:
    - inode_table = 1000000 * 256 / (1024 * 1024) = 244.14 MB
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "244"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
