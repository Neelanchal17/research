#!/usr/bin/env python3
"""
Reference answer for: RAID Level Comparison for Sequential Workload

Answer Derivation:
Formulas from code:
- RAID-0: num_disks * seq_bandwidth = 10 * 200 = 2000 MB/s
- RAID-1: (num_disks/2) * seq_bandwidth = 5 * 200 = 1000 MB/s
- RAID-5: (num_disks-1) * seq_bandwidth = 9 * 200 = 1800 MB/s
- Maximum is RAID-0 at 2000 MB/s
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "2000 MB/s"

def get_reference_answer() -> str:
    """Return the reference answer."""
    return EXPECTED_ANSWER


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(f"Answer: {get_reference_answer()}")
