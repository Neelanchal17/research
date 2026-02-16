#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 10: GC-Induced Latency Spikes

Answer Derivation:
Formulas from code:
- valid_pages = 256 * 0.78 = 200 pages (approximately)
- copy_time = 200 * (100 + 100) us / 1000 = 40 ms
- erase_time = 2000 us / 1000 = 2 ms
- total_gc_delay = 40 + 2 = 42 ms
- Latency spike = 42 ms / 0.1 ms = 420x normal latency
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "42 ms"

def get_reference_answer() -> str:
    return EXPECTED_ANSWER

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)

if __name__ == "__main__":
    print(get_reference_answer())
