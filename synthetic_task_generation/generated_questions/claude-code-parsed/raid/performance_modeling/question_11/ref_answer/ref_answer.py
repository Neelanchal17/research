#!/usr/bin/env python3
"""
Reference answer for: RAID Rebuild Time with Bandwidth Allocation

Answer Derivation:
Formulas from code:
- data_mb = capacity_per_disk_tb * 1000 * 1000 = 2 * 1,000,000 = 2,000,000 MB
- effective_bw = disk_seq_bandwidth_mbs * rebuild_bandwidth_fraction = 100 * 0.25 = 25 MB/s
- rebuild_seconds = data_mb / effective_bw = 2,000,000 / 25 = 80,000 seconds
- rebuild_hours = rebuild_seconds / 3600 = 80,000 / 3600 = 22.2 hours
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "22.2 hours"

def get_reference_answer() -> str:
    """Return the reference answer."""
    return EXPECTED_ANSWER


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(f"Answer: {get_reference_answer()}")
