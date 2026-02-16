#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 6: Superblock

Answer Derivation:
    The superblock contains file system-wide metadata:
    - Total number of blocks and inodes
    - Block size
    - Number of free blocks/inodes
    - Location of inode table and data blocks
    - File system state (clean, dirty)
    - Magic number to identify file system type
    
    The superblock is critical - corruption can make the entire file system unreadable, which is why many file systems keep backup copies.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return "B"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
