#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 05: Read-After-Write Performance Impact

Answer Derivation:
    Formulas from code:
    - verified_write_latency = 200 + 100 = 300 us
    - latency_ratio = 200 / 300 = 0.667
    - verified_iops = 100000 * 0.667 = 66666
    - throughput_reduction = (100000 - 66666) / 100000 * 100 = 33.3%
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return "33"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
