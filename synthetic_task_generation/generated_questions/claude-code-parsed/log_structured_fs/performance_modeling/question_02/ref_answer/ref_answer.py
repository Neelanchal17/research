#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 02: Effective Write Bandwidth

Answer Derivation:
Formulas from code:
- position_time = 8 + 4.17 = 12.17 ms
- r_t = 180 * 0.01217 = 2.19
- efficiency = 32 / (32 + 2.19) = 0.936
- effective_bandwidth = 0.936 * 180 = 168.5 MB/s
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = 169

def get_reference_answer() -> str:
    return str(EXPECTED_ANSWER)

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(EXPECTED_ANSWER))

if __name__ == "__main__":
    print(get_reference_answer())
