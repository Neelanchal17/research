#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 22: Interrupt Rate Capacity Planning

Answer Derivation:
    Formulas from code:
    - available_us = 1,000,000 * 0.80 = 800,000 us
    - max_interrupts = 800,000 / 4 = 200,000 interrupts/sec
    - max_iops_no_coalescing = 200,000 IOPS
    - max_iops_with_coalescing = 200,000 * 8 = 1,600,000 IOPS
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "1600000 IOPS"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
