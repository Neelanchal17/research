#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 1: Inode Structure

Answer Derivation:
    The file name is NOT stored in the inode. File names are stored in directory entries, which map names to inode numbers. The inode contains:
    - File metadata (size, timestamps, permissions, ownership)
    - Type of file (regular, directory, symlink, etc.)
    - Pointers to data blocks (direct, indirect)
    - Link count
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
