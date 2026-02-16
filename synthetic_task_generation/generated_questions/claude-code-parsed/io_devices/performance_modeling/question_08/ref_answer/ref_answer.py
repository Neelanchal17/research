#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 8: Interrupt Coalescing Analysis

Answer Derivation:
    Formulas from code:
    - events_per_us = 50000 / 1000000 = 0.05 events/us
    - avg_batch_size = 0.05 * 100 = 5 events per batch
    - interrupt_rate = 50000 / 5 = 10000 interrupts/sec
    - cpu_time_per_int = 5 + 5 * 0.5 = 7.5 us
    - added_latency = 100 / 2 = 50 us
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer."""
    return "5"



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
