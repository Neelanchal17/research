#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 4: Interrupt Rate Calculation

Answer Derivation:
    Formulas from code:
    - packets_per_second = (10 * 1e9) / (1500 * 8) = 833,333 packets/sec
    - interrupts_per_second = 833,333
    - cpu_time_ms = 833,333 * 3 / 1000 = 2500 ms per second
    - cpu_utilization = 2500 / 1000 * 100 = 250%
    - This shows interrupt-per-packet is not viable at 10 Gbps
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "250%"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
