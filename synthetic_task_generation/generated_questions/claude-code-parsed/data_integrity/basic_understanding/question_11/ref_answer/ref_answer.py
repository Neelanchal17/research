#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 11: Checksum Collision

Answer Derivation:
    A collision occurs when different data produces the same checksum. It's unavoidable because checksums compress large data (e.g., 4KB) into small summaries (e.g., 8 bytes). By the pigeonhole principle, many different inputs must map to the same output.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return "B"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
