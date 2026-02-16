#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Basic Understanding - Question 12

Answer Derivation:
Garbage collection process:
1. Select a victim block (often the one with most invalid pages)
2. Read all VALID pages from the victim block
3. Write (copy) these valid pages to free pages elsewhere
4. Erase the entire victim block (makes all pages in block available)
5. The erased block becomes free for future writes

This copy-before-erase is necessary because flash can only erase at block granularity.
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
