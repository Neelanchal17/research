#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 03: Garbage Collection Overhead

Answer Derivation:
Formulas from code:
- segment_read_time = 4 / 150 * 1000 = 26.67 ms
- live_data = 4 * 0.6 = 2.4 MB
- live_write_time = 2.4 / 150 * 1000 = 16 ms
- total_clean_time = 26.67 + 16 + 2 * 10 = 62.67 ms
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = 63

def get_reference_answer() -> str:
    return str(EXPECTED_ANSWER)

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(EXPECTED_ANSWER))

if __name__ == "__main__":
    print(get_reference_answer())
