#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 02: Fragment Efficiency

Answer Derivation:
    Formulas from code:
    - waste_per_file_no_frag = 4096 - 300 = 3796 bytes
    - fragments_needed = ceil(300 / 512) = 1
    - waste_per_file_with_frag = 512 - 300 = 212 bytes
    - total_waste_no_frag = 500 * 3796 / 1024 = 1854 KB
    - total_waste_with_frag = 500 * 212 / 1024 = 103 KB
    - space_saved = 1854 - 103 = 1751 KB
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "1750"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
