#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Basic Understanding - Question 07

Answer Derivation:
The FTL serves several critical functions:
- Translates logical block addresses (LBA) from the host to physical page addresses (PPA)
- Hides flash-specific constraints (erase-before-write, block-level erase) from the host
- Manages garbage collection, wear leveling, and bad block management
- Makes the SSD appear as a regular block device to the host OS
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "B"

def get_reference_answer() -> str:
    return f"Answer: {EXPECTED_ANSWER}"

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)

if __name__ == "__main__":
    print(get_reference_answer())
