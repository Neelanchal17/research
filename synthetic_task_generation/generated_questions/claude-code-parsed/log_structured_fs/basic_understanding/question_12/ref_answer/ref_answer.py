#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 12: Segment Utilization and Cleaning Cost

Answer Derivation:
To clean a segment:
1. Read operations: The cleaner must read all 100 blocks from the segment to examine them and extract live data
2. Write operations: The 30 live blocks (30% of 100) must be written to a new location in the log
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = ""

def get_reference_answer() -> str:
    return EXPECTED_ANSWER

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)

if __name__ == "__main__":
    print(get_reference_answer())
