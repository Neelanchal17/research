#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 12: Multi-Queue I/O Scaling

Answer Derivation:
    Formulas from code:
    - With 16 queues: cpus_per_queue = 16/16 = 1
    - contention_factor = 1.0 (no contention with 1 CPU per queue)
    - iops_per_cpu = 100000 / 1.0 = 100000 IOPS
    - total_system_iops = 100000 * 16 = 1,600,000 IOPS
    
    With 1 queue (for comparison):
    - contention_factor = (50 + 200) / 50 = 5.0
    - iops_per_cpu = 100000 / 5 = 20000 IOPS
    - total = 20000 * 16 = 320000 IOPS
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
