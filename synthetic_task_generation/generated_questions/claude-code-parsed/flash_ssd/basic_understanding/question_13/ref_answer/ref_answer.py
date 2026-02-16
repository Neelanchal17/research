#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Basic Understanding - Question 13

Answer Derivation:
TRIM (or UNMAP in SCSI) command:
- Sent by OS/file system when files are deleted or blocks are freed
- Tells SSD that specific logical blocks no longer contain valid data
- Allows SSD to mark corresponding physical pages as invalid immediately
- Enables more efficient garbage collection (SSD knows about dead data sooner)
- Without TRIM, SSD only learns about stale data during overwrites
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "B"

def get_reference_answer() -> str:
    return f"Answer: {EXPECTED_ANSWER}"

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)

if __name__ == "__main__":
    print(get_reference_answer())
