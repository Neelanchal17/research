#!/usr/bin/env python3
"""
Reference answer for: RAID Write Latency Comparison

Answer Derivation:
Formula from code: raid5_latency = 2 * disk_latency_ms
- disk_latency_ms = 8.0 ms
- RAID-5 small write latency = 2 * 8 = 16 ms
- This is 2x RAID-0 latency (8 ms) due to read-modify-write cycle
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "16 ms"

def get_reference_answer() -> str:
    """Return the reference answer."""
    return EXPECTED_ANSWER


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(f"Answer: {get_reference_answer()}")
