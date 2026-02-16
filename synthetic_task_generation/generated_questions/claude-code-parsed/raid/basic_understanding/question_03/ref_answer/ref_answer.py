#!/usr/bin/env python3
"""
Reference answer for: Mirroring Concept

Answer Derivation:
RAID-1 (mirroring) maintains exactly two identical copies of each data block on separate disks. When data is written, it is written to both disks simultaneously. This provides fault tolerance because if one disk fails, the data can be read from the surviving disk. The tradeoff is that usable capacity is halved compared to the total disk capacity.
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
