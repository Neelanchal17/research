#!/usr/bin/env python3
"""
Reference answer for: RAID Capacity and Storage Efficiency

Answer Derivation:
Formula (from code): capacity = (num_disks - 1) * capacity_per_disk_tb
- num_disks = 12
- capacity_per_disk_tb = 4.0 TB
- data_disks = 12 - 1 = 11
- Usable capacity = 11 * 4 = 44 TB
- Efficiency = 11/12 * 100 = 91.7%
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "44 TB"

def get_reference_answer() -> str:
    """Return the reference answer."""
    return EXPECTED_ANSWER


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(f"Answer: {get_reference_answer()}")
