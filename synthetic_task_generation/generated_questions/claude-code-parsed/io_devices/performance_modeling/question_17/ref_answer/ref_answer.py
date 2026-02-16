#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 17: Hybrid Polling-Interrupt Threshold

Answer Derivation:
    Formulas from code:
    - interrupt_cost = 5000 + 2000 = 7000 cycles
    - breakeven_iterations = 7000 / 50 = 140 iterations
    - iteration_time = 50 / 3.0 = 16.67 ns
    - breakeven_time = 140 * 16.67 / 1000 = 2.33 us
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "2.33 us"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
