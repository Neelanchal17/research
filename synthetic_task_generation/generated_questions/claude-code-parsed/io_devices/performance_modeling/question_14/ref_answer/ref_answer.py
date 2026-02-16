#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 14: Interrupt Overhead Impact

Answer Derivation:
    Formulas from code:
    - total_handling_us = 500000 * 3 = 1,500,000 us per second
    - overhead = 1,500,000 / 1,000,000 * 100 = 150%
    - This means the system is overloaded without coalescing
    - With coalescing: interrupts = 1e6 / 50 = 20,000/sec
    - With coalescing overhead = 20,000 * 3 / 1e6 * 100 = 6%
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "150%"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
