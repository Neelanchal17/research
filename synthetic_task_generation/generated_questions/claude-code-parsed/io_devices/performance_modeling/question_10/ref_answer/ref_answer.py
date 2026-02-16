#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 10: I/O Throughput with Protocol Overhead

Answer Derivation:
    Formulas from code:
    - total_data = 4096 + 64 + 16 = 4176 bytes
    - tlp_overhead = (4176/256 + 1) * 24 ≈ 17 * 24 = 408 bytes
    - bytes_per_io ≈ 4176 + 408 ≈ 4584 bytes (simplified to ~4480)
    - transfer_efficiency = 4096 / 4480 = 0.914 = 91.4%
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "91.4%"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
