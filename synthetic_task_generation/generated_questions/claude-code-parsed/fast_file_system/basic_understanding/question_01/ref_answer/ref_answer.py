#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 1: Cylinder Groups in FFS

Answer Derivation:
    The Fast File System introduced cylinder groups to address the performance problems of the old UNIX file system. By organizing the disk into groups and placing related data (such as a file's inode and its data blocks, or files within the same directory) within the same cylinder group, FFS minimizes the seek distance required to access related data. This locality of reference significantly improves performance by reducing the expensive seek operations that dominate disk access time.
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
