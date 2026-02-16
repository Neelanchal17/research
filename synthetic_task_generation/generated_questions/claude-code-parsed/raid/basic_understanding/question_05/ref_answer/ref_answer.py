#!/usr/bin/env python3
"""
Reference answer for: RAID-0 Capacity Formula

Answer Derivation:
RAID-0 uses pure striping with no redundancy. All disk space is available for data storage, so with N disks each of capacity B, the total usable capacity is N * B. This is the maximum capacity achievable but provides no fault tolerance - if any single disk fails, all data in the array is lost.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "B"

def get_reference_answer() -> str:
    """Return the reference answer."""
    return EXPECTED_ANSWER

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)

if __name__ == "__main__":
    print(f"Answer: {get_reference_answer()}")
