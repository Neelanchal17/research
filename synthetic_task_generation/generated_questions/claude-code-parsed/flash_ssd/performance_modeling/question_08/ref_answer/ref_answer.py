#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 8: Read/Write Latency Comparison

Answer Derivation:
Formulas from code:
- page_read_latency = 50 us
- page_program_latency = 500 us
- read_write_ratio = 500 / 50 = 10
- Writes are 10x slower than reads
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "10"

def get_reference_answer() -> str:
    return EXPECTED_ANSWER

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)

if __name__ == "__main__":
    print(get_reference_answer())
