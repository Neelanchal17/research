#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 5: Recursive Update Problem

Answer Derivation:
In a naive log-structured approach without the imap, when a data block is updated, the inode must also be rewritten (to point to the new data location), and then the directory entry must be updated (to point to the new inode location), potentially cascading up to the root. The imap solves this by providing a fixed level of indirection: when an inode moves, only the imap entry needs updating, not the directory. Since the imap is compact and can be cached in memory, this breaks the chain of recursive updates.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "C"

def get_reference_answer() -> str:
    return EXPECTED_ANSWER

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)

if __name__ == "__main__":
    print(get_reference_answer())
