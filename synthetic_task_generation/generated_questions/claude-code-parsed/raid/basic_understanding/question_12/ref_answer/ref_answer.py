#!/usr/bin/env python3
"""
Reference answer for: Parity Disk Bottleneck and Rotating Parity

Answer Derivation:
In RAID-4, every write operation requires updating the dedicated parity disk, making it a bottleneck that limits write throughput. RAID-5 distributes parity blocks across all disks in a rotating pattern, so write operations can update parity on different disks. This eliminates the single-disk bottleneck and allows better parallel write performance. Both RAID-4 and RAID-5 have the same capacity efficiency and can tolerate exactly one disk failure.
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
