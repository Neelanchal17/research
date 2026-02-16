#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 07: Checkpoint Region Update Impact

Answer Derivation:
Formulas from code:
- data_between_cr = 50 * 30 = 1500 MB
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = 1500

def get_reference_answer() -> str:
    return str(EXPECTED_ANSWER)

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(EXPECTED_ANSWER))

if __name__ == "__main__":
    print(get_reference_answer())
