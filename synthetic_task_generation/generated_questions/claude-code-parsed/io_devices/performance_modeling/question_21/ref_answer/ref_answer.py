#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 21: I/O Scheduler Throughput Model

Answer Derivation:
    Formulas from code:
    - transfer_time = 64 / 1024 / 150 * 1000 = 0.42 ms
    - fifo_request_time = 8.0 + 4.0 + 0.42 = 12.42 ms
    - fifo_iops = 1000 / 12.42 = 80.5 ≈ 81 IOPS
    - elevator_request_time = 3.2 + 4.0 + 0.42 = 7.62 ms
    - elevator_iops = 1000 / 7.62 = 131 IOPS
    - improvement_ratio = 131 / 81 = 1.62x
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "81 IOPS"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
