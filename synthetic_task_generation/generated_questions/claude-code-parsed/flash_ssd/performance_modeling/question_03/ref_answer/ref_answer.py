#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 3: Garbage Collection Overhead

Answer Derivation:
Formulas from code:
- valid_pages = 256 * 0.75 = 192 pages
- gc_read_time = 192 * 50 us / 1000 = 9.6 ms
- gc_write_time = 192 * 200 us / 1000 = 38.4 ms
- gc_erase_time = 2000 us / 1000 = 2.0 ms
- total_gc_time = 9.6 + 38.4 + 2.0 = 50.0 ms
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "50 ms"

def get_reference_answer() -> str:
    return EXPECTED_ANSWER

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)

if __name__ == "__main__":
    print(get_reference_answer())
