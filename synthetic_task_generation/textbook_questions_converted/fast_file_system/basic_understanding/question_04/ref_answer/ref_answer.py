#!/usr/bin/env python3
"""
Reference answer for: FFS Manyfiles Allocation Policy

FFS uses two different placement policies:
1. Files: Place inode in same group as parent directory
2. Directories: Place in group with most free inodes
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> Response_structure:
    """Return the reference answer."""
    return Response_structure(
        question_1_answer="B",    # Files go to same group as parent
        question_2_answer="B",    # Directories go to group with most free inodes
        question_3_answer=True,   # Files in /j go to same group as /j
        question_4_answer="B",    # Improves locality for directory operations
        question_5_answer="B"     # Spreads directories to balance load
    )


if __name__ == "__main__":
    answer = get_reference_answer()
    print(f"Reference answer: {answer}")
