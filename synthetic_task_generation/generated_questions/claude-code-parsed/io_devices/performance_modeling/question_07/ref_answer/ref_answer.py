#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 7: Memory-Mapped I/O Latency

Answer Derivation:
    Formulas from code:
    - mmio_read_cycles = 4 + 500 = 504 cycles
    - mmio_read_ns = 504 / 4.0 = 126 ns
    - latency_ratio = 504 / 4 = 126x slower than L1 hit
    - reads_per_us = 1000 / 126 = 7.94 reads/us
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "126 ns"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
