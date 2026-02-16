#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 06: Transaction Latency Breakdown

Answer Derivation:
    Formulas from code:
    - transfer_time(1 block) = (1 * 4 / 1024) / 200 * 1000 = 0.0195 ms
    - data_write_latency = 5.0 + 0.02 = 5.02 ms
    - journal_blocks = 1 + 2 + 1 = 4 blocks
    - journal_write_latency = (4 * 4 / 1024) / 200 * 1000 = 0.078 ms
    - total_latency = 5.02 + 0.08 + 5.0 = 10.1 ms
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return "10"

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))


if __name__ == "__main__":
    print(get_reference_answer())
