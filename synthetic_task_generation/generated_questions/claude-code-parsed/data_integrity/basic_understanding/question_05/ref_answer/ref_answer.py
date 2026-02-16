#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 5: Lost Write Detection

Answer Derivation:
    A lost write occurs when the disk reports success but never actually writes the data. The old data at that location has its original valid checksum and matching physical ID, so basic checksum verification passes. This is why systems like ZFS store checksums in parent blocks (inodes) to detect this failure mode.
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
