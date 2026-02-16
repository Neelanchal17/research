#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 11: Inode Table Location

Answer Derivation:
    The typical disk layout is:
    1. Superblock (file system metadata)
    2. Inode bitmap (tracks free/used inodes)
    3. Data bitmap (tracks free/used data blocks)
    4. Inode table (fixed region holding all inodes)
    5. Data blocks (actual file contents)
    
    Having inodes in a dedicated region allows efficient inode allocation and lookup by inode number. The inode table size is fixed at file system creation.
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
