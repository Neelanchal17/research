#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 1: Disk Failure Modes

Answer Derivation:
    Modern disks exhibit two types of partial failures:
    - Latent Sector Errors (LSEs): The disk detects the error via ECC and returns an error
    - Block Corruption: Silent failures where data is corrupted but disk doesn't detect it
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
