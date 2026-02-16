#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 15: Bus Bandwidth Utilization

Answer Derivation:
    Formulas from code:
    - total = 3.5 + 12.5 + 0.5 = 16.5 GB/s max
    - total_demand = 16.5 * 0.5 = 8.25 GB/s
    - link_utilization = 8.25 / 8.0 * 100 = 103.125%
    - is_oversubscribed = Yes (> 100%)
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "103%"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
