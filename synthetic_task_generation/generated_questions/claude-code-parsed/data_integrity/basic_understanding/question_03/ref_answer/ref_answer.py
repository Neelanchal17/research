#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 3: Checksum Functions Comparison

Answer Derivation:
    Common checksum functions for storage integrity are XOR, addition, Fletcher, and CRC. While SHA-256 could theoretically be used, it's primarily a cryptographic hash and is too slow for typical storage checksum use cases.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return "A, B, C, D"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
