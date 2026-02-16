#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 3: I/O Bus Bandwidth Utilization

Answer Derivation:
    Formulas from code:
    - total_raw_bandwidth = 8.0 * 4 = 32 Gbps
    - total_encoded_bandwidth = 6.4 * 4 = 25.6 Gbps
    - effective_bandwidth = 25.6 * (256 / 276) = 23.27 Gbps
    - bus_utilization = 20 / 25.6 * 100 = 78.13%
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "25.6 Gbps"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
