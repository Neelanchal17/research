#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 5: Device Latency Components

Answer Derivation:
    Formulas from code:
    - software_overhead = 5 + 2 + 1 + 3 = 11 us
    - blocks_4kb = 16 / 4 = 4 blocks
    - transfer_time = (10 + 1) * 4 = 44 us
    - total_latency = 11 + 50 + 44 = 105 us
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "105 us"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
