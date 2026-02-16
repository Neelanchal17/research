#!/usr/bin/env python3
"""
Reference answer for: RAID-0 Sequential Throughput

Answer Derivation:
Formula (from code): throughput = num_disks * seq_bandwidth_per_disk
- num_disks = 8
- seq_bandwidth_per_disk = 150.0 MB/s
- Throughput = 8 * 150 = 1200 MB/s
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "1200 MB/s"

def get_reference_answer() -> str:
    """Return the reference answer."""
    return EXPECTED_ANSWER


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(f"Answer: {get_reference_answer()}")
