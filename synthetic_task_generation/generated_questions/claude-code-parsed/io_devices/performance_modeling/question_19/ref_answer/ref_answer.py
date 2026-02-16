#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 19: Device Driver Latency Breakdown

Answer Derivation:
    Formulas from code:
    - software_overhead = 0.5 + 2.0 + 1.0 + 3.0 + 2.0 + 0.5 = 9.0 us
    - hardware_time = 50.0 us
    - total_latency = 9.0 + 50.0 = 59.0 us
    - overhead_percentage = 9.0 / 59.0 * 100 = 15.25%
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "9 us"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
