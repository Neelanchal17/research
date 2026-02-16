#!/usr/bin/env python3
"""
Reference answer for: RAID-4 Random Write Throughput

Answer Derivation:
Formula (from code): write_iops = random_iops_per_disk / 2
- random_iops_per_disk = 200
- The dedicated parity disk is the bottleneck
- Each write requires 2 I/Os on parity disk (read old parity + write new parity)
- Write IOPS = 200 / 2 = 100 IOPS
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "100 IOPS"

def get_reference_answer() -> str:
    """Return the reference answer."""
    return EXPECTED_ANSWER


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(f"Answer: {get_reference_answer()}")
