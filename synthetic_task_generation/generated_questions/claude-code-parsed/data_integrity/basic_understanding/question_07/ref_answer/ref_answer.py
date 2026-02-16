#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 7: Checksum Space Overhead

Answer Derivation:
    Space overhead = checksum_size / data_size × 100
    = 8 / 4096 × 100 = 0.195%
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return "0.195"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
