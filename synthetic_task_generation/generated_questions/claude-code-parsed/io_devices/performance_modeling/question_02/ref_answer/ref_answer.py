#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 2: DMA vs Programmed I/O Efficiency

Answer Derivation:
    Formulas from code:
    - dma_transfer_cycles = 5000 + 10000 = 15000 cycles
    - min_dma_transfer_size = 15000 / 4 = 3750 bytes
    - For 64KB: pio_cycles = 4 * 65536 = 262144 cycles
    - For 64KB: time_saved = (262144 - 15000) / 2500 = 98.86 us
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "3750 bytes"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
