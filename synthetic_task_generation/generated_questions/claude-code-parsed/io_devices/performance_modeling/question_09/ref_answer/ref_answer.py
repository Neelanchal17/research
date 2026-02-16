#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 9: Device Driver CPU Utilization

Answer Derivation:
    Formulas from code:
    - time_per_io = 2.0 + 0.5 + 1.5 = 4.0 us
    - cycles_per_io = 4.0 * 3.0 * 1000 = 12000 cycles
    - cpu_time_ms = 100000 * 4.0 / 1000 = 400 ms per second
    - single_core_util = 400 / 1000 * 100 = 40%
    - system_util = 40 / 8 = 5%
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "40%"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
