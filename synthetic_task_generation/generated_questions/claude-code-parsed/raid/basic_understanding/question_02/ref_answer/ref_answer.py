#!/usr/bin/env python3
"""
Reference answer for: Striping Concept

Answer Derivation:
A chunk (or stripe unit) is the unit of data written to each disk before the RAID controller moves to the next disk in the array. For example, with a 64KB chunk size, the first 64KB goes to disk 0, the next 64KB to disk 1, and so on. The chunk size is a configurable parameter that affects performance characteristics of the RAID array.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "B"

def get_reference_answer() -> str:
    """Return the reference answer."""
    return EXPECTED_ANSWER

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)

if __name__ == "__main__":
    print(f"Answer: {get_reference_answer()}")
