#!/usr/bin/env python3
"""
Reference answer for: RAID-4 and RAID-5 Capacity Formula

Answer Derivation:
Both RAID-4 and RAID-5 use parity-based redundancy, where one disk's worth of capacity is dedicated to storing parity information across the array. With N disks each of capacity B, the usable capacity is (N-1) * B. For example, with 5 disks of 1TB each, the usable capacity is 4TB (one disk worth for parity).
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
