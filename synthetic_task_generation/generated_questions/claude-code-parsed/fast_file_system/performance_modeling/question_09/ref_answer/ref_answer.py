#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 09: Symbolic Link Storage Efficiency

Answer Derivation:
    Formulas from code:
    - inode_kb = 1000 * 128 / 1024 = 125 KB
    - storage_no_inline = 125 + 1000 * 4 = 4125 KB
    - storage_with_inline = 125 + 200 * 4 = 925 KB
    - space_saved = 4125 - 925 = 3200 KB
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "3200"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
