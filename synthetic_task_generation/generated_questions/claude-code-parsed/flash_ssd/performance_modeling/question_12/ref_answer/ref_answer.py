#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 12: SSD Overprovisioning Analysis

Answer Derivation:
Formulas from code:
- op_ratio = (512 - 256) / 256 = 256 / 256 = 1.0
- write_amplification_factor = 1 + 1/1.0 = 2.0
- effective_write_speed = 500 / 2.0 = 250 MB/s
- Compared to 7% OP (WAF ≈ 16), endurance is 16/2 = 8x better
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "2.0"

def get_reference_answer() -> str:
    return EXPECTED_ANSWER

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)

if __name__ == "__main__":
    print(get_reference_answer())
