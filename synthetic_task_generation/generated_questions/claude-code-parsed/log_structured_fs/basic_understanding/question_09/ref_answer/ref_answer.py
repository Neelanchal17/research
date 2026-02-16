#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 9: Copy-on-Write Behavior

Answer Derivation:
In LFS, blocks are never modified in place. When a file is updated, the new version of the data (and the updated inode, imap entries, etc.) is written to a new location at the head of the log. The old versions remain on disk until garbage collection reclaims them. This copy-on-write approach enables sequential writes and simplifies crash recovery, as old consistent versions remain intact until explicitly cleaned.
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
