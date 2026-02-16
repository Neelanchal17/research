#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 11: Flash Reliability and Bit Error Rate

Answer Derivation:
Formulas from code:
- doublings = 2000 / 500 = 4
- rber_at_2000 = 1e-9 * 2^4 = 1e-9 * 16 = 16e-9 (or 1.6e-8)
- Expected errors per 4KB page = 16e-9 * 32768 bits ≈ 0.52 errors
- ECC can handle 40 bits/KB, so still sufficient
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "16e-9 (or 1.6e-8)"

def get_reference_answer() -> str:
    return EXPECTED_ANSWER

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)

if __name__ == "__main__":
    print(get_reference_answer())
