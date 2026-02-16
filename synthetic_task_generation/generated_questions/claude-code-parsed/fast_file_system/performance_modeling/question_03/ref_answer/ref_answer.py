#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 03: Rotational Delay Optimization

Answer Derivation:
    Formulas from code:
    - rotation_time = 60000 / 7200 = 8.33 ms
    - time_per_sector = 8.33 / 200 = 0.0417 ms
    - read_time = 2 * 0.0417 = 0.0833 ms per block
    - wait_sectors = 200 - 2 = 198
    - wait_per_block = 198 * 0.0417 = 8.25 ms
    - read_time_no_opt = 0.0833 + 9 * (8.25 + 0.0833) = 75 ms
    - read_time_with_opt = 10 * 3 * 0.0417 = 1.25 ms
    - savings = 75 - 1.25 = 74 ms
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "74"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
