#!/usr/bin/env python3
"""
Reference answer for: RAID-5 Performance Under Disk Failure

Answer Derivation:
Formulas from code:
- surviving_disks = num_disks - failed_disks = 5 - 1 = 4
- total_surviving_iops = surviving_disks * random_iops_per_disk = 4 * 150 = 600
- degraded_iops = total_surviving_iops / surviving_disks = 600 / 4 = 150 IOPS
- This is an 80% reduction from normal mode (750 IOPS → 150 IOPS)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "150 IOPS"

def get_reference_answer() -> str:
    """Return the reference answer."""
    return EXPECTED_ANSWER


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(f"Answer: {get_reference_answer()}")
