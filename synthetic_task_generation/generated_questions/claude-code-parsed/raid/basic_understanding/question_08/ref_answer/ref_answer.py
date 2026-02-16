#!/usr/bin/env python3
"""
Reference answer for: Fault Tolerance Comparison

Answer Derivation:
RAID-0 provides no fault tolerance - any single disk failure results in complete data loss. RAID-1 (mirroring) can tolerate one disk failure because every block has a duplicate copy. RAID-4 and RAID-5 can tolerate one disk failure because the parity information allows reconstruction of any single failed disk data. Thus RAID-1, RAID-4, and RAID-5 all tolerate exactly one disk failure.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "D"

def get_reference_answer() -> str:
    """Return the reference answer."""
    return EXPECTED_ANSWER

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)

if __name__ == "__main__":
    print(f"Answer: {get_reference_answer()}")
