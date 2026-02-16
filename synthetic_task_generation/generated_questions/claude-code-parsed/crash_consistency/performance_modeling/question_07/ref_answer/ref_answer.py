#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 07: Batching Efficiency

Answer Derivation:
    Formulas from code:
    - journal_blocks_no_batch = 100 * 5 = 500 blocks/s
    - total_io_no_batch = 500 + 100 * 3 = 800 blocks/s
    - batches_per_sec = 100 / 10 = 10
    - journal_blocks_batched = 10 * 22 = 220 blocks/s
    - total_io_batched = 220 + 10 * 20 = 420 blocks/s
    - io_reduction_pct = (800 - 420) / 800 * 100 = 47.5%
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return "47"

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))


if __name__ == "__main__":
    print(get_reference_answer())
