#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 20: Memory-Mapped I/O vs Port I/O

Answer Derivation:
    Formulas from code:
    - mmio_speedup = port_io_cycles / mmio_cycles = 100 / 50 = 2x
    - For 1000 accesses:
      - port_io_time = 1000 * 100 / 2.5 / 1000 = 40 us
      - mmio_time = 1000 * 50 / 2.5 / 1000 = 20 us
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "2"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
