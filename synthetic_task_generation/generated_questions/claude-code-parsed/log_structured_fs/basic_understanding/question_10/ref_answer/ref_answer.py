#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 10: Roll Forward Recovery

Answer Derivation:
After a crash, LFS recovery starts from the checkpoint region (CR), which points to the last consistent state. However, writes made after the last checkpoint but before the crash may also be valid and recoverable. Roll forward scans the log segments written after the checkpoint, examining segment summary blocks to identify and recover these updates. This allows LFS to recover more recent data than what was captured in the periodic checkpoint, minimizing data loss.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "B"

def get_reference_answer() -> str:
    return EXPECTED_ANSWER

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)

if __name__ == "__main__":
    print(get_reference_answer())
