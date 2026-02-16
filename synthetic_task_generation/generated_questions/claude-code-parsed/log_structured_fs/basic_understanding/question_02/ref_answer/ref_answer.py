#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 2: Inode Map Purpose

Answer Derivation:
In LFS, inodes are not stored at fixed disk locations like in traditional file systems. Instead, they are written to new locations as part of the log whenever they are updated. The inode map (imap) provides an indirection layer that maps each inode number to its current disk address, allowing the file system to locate inodes efficiently despite their changing positions on disk.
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
