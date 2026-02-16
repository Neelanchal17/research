#!/usr/bin/env python3
"""
Reference answer for: RAID-10 vs RAID-01 Configuration

Answer Derivation:
In RAID-10 with 4 disks (2 mirrored pairs), after one disk fails, the surviving mirror still protects that data. A second failure is only catastrophic if it hits the mirror partner of the already-failed disk. In RAID-01 with 4 disks (2 striped sets mirrored), losing one disk destroys an entire stripe set. Any second disk failure in the surviving stripe set causes complete data loss. Therefore RAID-10 offers better fault tolerance after an initial failure.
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
