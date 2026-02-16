#!/usr/bin/env python3
"""
Reference answer for: Mixed Workload RAID Performance

Answer Derivation:
Formulas from code:
- read_iops = num_disks * random_iops_per_disk = 6 * 200 = 1200 IOPS
- write_iops = (num_disks * random_iops_per_disk) / 4 = 1200 / 4 = 300 IOPS
- mixed_iops = read_fraction * read_iops + write_fraction * write_iops
- mixed_iops = 0.70 * 1200 + 0.30 * 300 = 840 + 90 = 930 IOPS
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "930 IOPS"

def get_reference_answer() -> str:
    """Return the reference answer."""
    return EXPECTED_ANSWER


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(f"Answer: {get_reference_answer()}")
