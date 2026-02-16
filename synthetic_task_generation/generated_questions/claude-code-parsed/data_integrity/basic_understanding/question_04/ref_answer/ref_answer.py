#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 4: Misdirected Write Detection

Answer Derivation:
    By storing the disk number and sector offset (physical ID) alongside the checksum, a misdirected write can be detected because the stored physical ID won't match the actual location where the block is found.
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
