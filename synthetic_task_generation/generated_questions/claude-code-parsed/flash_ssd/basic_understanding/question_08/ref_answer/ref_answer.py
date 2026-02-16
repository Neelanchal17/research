#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Basic Understanding - Question 08

Answer Derivation:
Direct-mapped FTL maps logical blocks directly to physical blocks:
- A) TRUE: Small updates require read-modify-write of entire block
- B) TRUE: Random writes trigger full block rewrites, causing high WA
- C) TRUE: Static mapping prevents effective wear distribution
- D) FALSE: Direct mapping actually has smaller tables (block-level)
- E) TRUE: Every overwrite requires expensive erase operation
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
