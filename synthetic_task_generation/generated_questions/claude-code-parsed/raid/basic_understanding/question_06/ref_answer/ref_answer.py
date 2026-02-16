#!/usr/bin/env python3
"""
Reference answer for: RAID-1 Capacity Formula

Answer Derivation:
RAID-1 uses mirroring, where each data block is duplicated on two disks. Therefore, half of the total raw capacity is used for storing mirror copies. With N disks each of capacity B, the usable capacity is (N * B) / 2. For example, with 4 disks of 1TB each (4TB total raw), the usable capacity is 2TB.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "C"

def get_reference_answer() -> str:
    """Return the reference answer."""
    return EXPECTED_ANSWER

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)

if __name__ == "__main__":
    print(f"Answer: {get_reference_answer()}")
