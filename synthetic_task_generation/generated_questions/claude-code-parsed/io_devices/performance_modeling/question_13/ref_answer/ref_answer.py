#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 13: DMA vs PIO Throughput Analysis

Answer Derivation:
    Formulas from code:
    - PIO: num_transfers = 1048576 / 4 = 262144
    - PIO cycles = 262144 * 100 = 26214400 cycles
    - PIO time = 26214400 / 3 = 8.738 ms
    - DMA: transfer_ns = 1048576 / 8 = 131072 ns
    - DMA total = 500 + 131072 + 2000 = 133572 ns = 0.134 ms
    - Speedup = 8.738 / 0.134 ≈ 65-67x
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "67"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
