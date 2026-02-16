#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 2: Per-Group Structures in FFS

Answer Derivation:
    Each cylinder group in FFS contains: (1) a copy of the superblock for redundancy, (2) an inode bitmap to track free/allocated inodes within the group, (3) a data bitmap to track free/allocated data blocks, (4) a portion of the inode table, and (5) the actual data blocks. The root directory inode is NOT replicated in each cylinder group - it exists only once in the file system (typically in a specific location). The superblock copies are for reliability in case the primary superblock becomes corrupted.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return "C"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
