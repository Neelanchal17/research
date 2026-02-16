#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 7: Reserved Space in FFS

Answer Derivation:
    The reserved space (typically 10%) ensures that even when users fill their quota, enough free blocks remain scattered throughout the disk for the file system to find contiguous allocations. When a disk becomes nearly full, finding contiguous free blocks becomes difficult, leading to fragmentation and poor performance. By reserving space, FFS maintains its ability to allocate blocks near related data (same cylinder group) even under heavy usage. Only root can use this reserved space in emergencies.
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
