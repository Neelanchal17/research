#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 1: Polling vs Interrupt Break-Even Analysis

Answer Derivation:
    Formulas from code:
    - breakeven_polls = 10000 / 200 = 50 polls
    - max_polling_time = 50 * 1 us = 50 us
    - At 50 us, both methods cost 10000 cycles
    - cpu_time = 10000 / (3.0 * 1000) = 3.33 us
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "50 us"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
