#!/usr/bin/env python3
"""
Reference answer for: RAID-1 Random Read Throughput

Answer Derivation:
Formula (from code): read_iops = num_disks * random_iops_per_disk
- num_disks = 6
- random_iops_per_disk = 180
- Read IOPS = 6 * 180 = 1080 IOPS
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "1080 IOPS"

def get_reference_answer() -> str:
    """Return the reference answer."""
    return EXPECTED_ANSWER


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(f"Answer: {get_reference_answer()}")
