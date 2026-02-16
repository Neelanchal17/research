#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Basic Understanding - Question 09

Answer Derivation:
Log-structured FTL (similar to log-structured file systems):
- Never overwrites data in place
- Always writes to the next available free page (append-only)
- When data is updated, new version goes to new location
- Old version is marked as invalid (stale)
- Garbage collection reclaims blocks with invalid pages
This approach avoids costly erase-before-write operations for updates.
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
