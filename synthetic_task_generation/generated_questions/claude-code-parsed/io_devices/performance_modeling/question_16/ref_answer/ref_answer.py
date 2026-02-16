#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 16: Polling Efficiency Model

Answer Derivation:
    Formulas from code:
    - polling_period = 20 / 4.0 = 5 ns per iteration
    - For 1us (1000 ns): iterations = 1000 / 5 = 200 iterations
    - cycles_consumed = 200 * 20 = 4000 cycles
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "200"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
