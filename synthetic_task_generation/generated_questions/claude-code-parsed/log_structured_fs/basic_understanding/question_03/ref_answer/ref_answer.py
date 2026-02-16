#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 3: Checkpoint Region Function

Answer Derivation:
The checkpoint region (CR) is stored at a fixed, known location on disk (typically two copies at the beginning and end of the disk for redundancy). It contains pointers to the most recent pieces of the inode map and other essential metadata. During recovery, LFS reads the CR to find the latest imap, which then allows it to locate all inodes and their data. The CR is updated periodically (e.g., every 30 seconds) to provide a consistent recovery point.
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
