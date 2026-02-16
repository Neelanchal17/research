#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 9: LSE During RAID Reconstruction

Answer Derivation:
    During reconstruction after a disk failure, RAID-5 has already lost its redundancy (the failed disk). If an LSE is found on one of the remaining disks while trying to reconstruct the failed disk's data, there's no way to recover that stripe - both the original disk data and the ability to compute it from parity are lost.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return "C"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
