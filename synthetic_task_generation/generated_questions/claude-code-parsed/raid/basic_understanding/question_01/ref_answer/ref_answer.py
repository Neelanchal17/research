#!/usr/bin/env python3
"""
Reference answer for: RAID Level Data Layout

Answer Derivation:
RAID-0 (striping) distributes data blocks across multiple disks in a round-robin fashion to improve performance, but provides no redundancy. If any disk fails, all data is lost. RAID-1 uses mirroring (data duplication). RAID-4 and RAID-5 both use parity for redundancy, with RAID-4 using a dedicated parity disk and RAID-5 distributing parity across all disks.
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
