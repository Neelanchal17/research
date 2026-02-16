#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 4: File Location Path

Answer Derivation:
To locate a file in LFS: (1) Read the checkpoint region (CR) at a fixed disk location to find pointers to the current inode map pieces; (2) Use the inode map to look up the disk address of the desired inode; (3) Read the inode to get pointers to the file's data blocks; (4) Read the data blocks. This indirection through the imap is necessary because inodes move around in the log.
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
