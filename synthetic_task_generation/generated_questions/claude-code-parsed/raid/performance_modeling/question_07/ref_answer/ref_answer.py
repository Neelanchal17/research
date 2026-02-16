#!/usr/bin/env python3
"""
Reference answer for: RAID Rebuild Time Calculation

Answer Derivation:
Formulas from code:
- data_to_rebuild_mb = capacity_per_disk_tb * 1000 * 1000 = 2 * 1,000,000 = 2,000,000 MB
- rebuild_time_seconds = data_to_rebuild_mb / rebuild_write_rate_mbs = 2,000,000 / 100 = 20,000 seconds
- rebuild_time_hours = rebuild_time_seconds / 3600 = 20,000 / 3600 = 5.56 hours
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "5.56 hours"

def get_reference_answer() -> str:
    """Return the reference answer."""
    return EXPECTED_ANSWER


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(f"Answer: {get_reference_answer()}")
