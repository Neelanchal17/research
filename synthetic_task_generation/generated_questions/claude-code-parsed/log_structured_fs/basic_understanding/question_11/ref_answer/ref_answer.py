#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 11: Block Liveness Determination

Answer Derivation:
The segment summary block records which file (inode number N) and which offset (T) each data block belongs to. To check liveness: (1) Read the segment summary to get (N, T) for block D; (2) Use the imap to find the current location of inode N; (3) Read inode N and check if its pointer at offset T equals D's address. If yes, D is live; if no (the inode points elsewhere or doesn't exist), D is dead and can be reclaimed. This is efficient because it requires only reading the segment summary and the current inode.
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
