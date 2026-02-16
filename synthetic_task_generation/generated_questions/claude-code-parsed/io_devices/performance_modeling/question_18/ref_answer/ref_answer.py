#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 18: DMA Channel Utilization

Answer Derivation:
    Formulas from code:
    - size_gb = 64 / (1024 * 1024) = 0.0000610 GB
    - transfer_time = 0.0000610 / 4.0 * 1e6 = 16 us
    - time_per_transfer = 1 + 16 = 17 us
    - max_transfers = (1e6 / 17) * 4 = 235,294 transfers/sec
    - max_throughput = 235,294 * 64 / 1048576 = 14.4 GB/s
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "17 us"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
