#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Basic Understanding - Question 05

Answer Derivation:
Write Amplification (WA) = Total Flash Writes / Host Writes
WA = 180 GB / 100 GB = 1.8

A write amplification of 1.8 means for every 1 GB written by the host, 1.8 GB is actually written to flash.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "A"

def get_reference_answer() -> str:
    return f"Answer: {EXPECTED_ANSWER}"

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)

if __name__ == "__main__":
    print(get_reference_answer())
