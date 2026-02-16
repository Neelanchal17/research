#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 01: Checksum CPU Overhead

Answer Derivation:
    Formulas from code:
    - checksum_work = 500 MB/s * 2 / 1024 = 0.977 GB/s
    - cpu_fraction = 0.977 / 5.0 = 0.195 ≈ 0.2
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return "0.2"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
