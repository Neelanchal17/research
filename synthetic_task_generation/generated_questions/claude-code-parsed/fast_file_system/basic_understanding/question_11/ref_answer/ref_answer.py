#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 11: Cylinder Group Summary

Answer Derivation:
    The cylinder group summary provides quick statistics without bitmap scanning:
    - Number of free data blocks
    - Number of free inodes
    - Free block counts by rotational position (for old optimization)

    When allocating, FFS can quickly check summaries to find a cylinder group with available space, then only scan that group's bitmap. Without summaries, finding free space would require scanning bitmaps across all cylinder groups. The summaries are cached in memory for even faster access. This hierarchical approach (summary → bitmap → block) significantly speeds up allocation.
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
