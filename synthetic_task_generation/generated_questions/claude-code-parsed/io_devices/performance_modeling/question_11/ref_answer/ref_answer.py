#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 11: Device Polling Interval Optimization

Answer Derivation:
    Formulas from code:
    - wasted_wait = interval_us / 2 = 10 / 2 = 5 us
    - avg_polls at 10us = (30 + 5) / 10 = 3.5 polls
    - polling_overhead = 3.5 * 100 / 3000 = 0.117 us
    - total_overhead = 0.117 + 5 = 5.117 us
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "5 us"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
