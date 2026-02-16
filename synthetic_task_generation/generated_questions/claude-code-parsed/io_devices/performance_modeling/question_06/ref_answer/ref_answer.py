#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 6: I/O Queue Depth Impact

Answer Derivation:
    Formulas from code:
    - base_iops = 1000000 / 100 = 10000 IOPS
    - base_throughput = 10000 * 4 / 1024 = 39.06 MB/s ≈ 40 MB/s
    - At QD8: effective_parallelism = min(8, 8) = 8
    - throughput_at_qd8 = 40 * 8 = 320 MB/s
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "320 MB/s"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
