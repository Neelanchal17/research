#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 05: Checkpoint Throughput Impact

Answer Derivation:
    Formulas from code:
    - fg_bw_during_checkpoint = 200 * 0.70 = 140 MB/s
    - fg_bw_no_checkpoint = 200 MB/s
    - avg_fg_bandwidth = (140 * 2 + 200 * 8) / 10 = (280 + 1600) / 10 = 188 MB/s
    - throughput_reduction = (200 - 188) / 200 * 100 = 6%
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return "188"

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))


if __name__ == "__main__":
    print(get_reference_answer())
