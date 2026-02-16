#!/usr/bin/env python3
"""
Reference answer for: FFS Inode Table Size Impact on Layout

Reducing inode table size causes files to overflow to other groups,
breaking locality and significantly increasing dirspan.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> Response_structure:
    """Return the reference answer."""
    return Response_structure(
        question_1_answer="B",    # Files overflow to other groups
        question_2_answer=4,      # 4 files fit (root takes 1 inode)
        question_3_answer=3,      # ~3x increase (81/27.33)
        question_4_answer=False,  # Hurts locality, not improves
        question_5_answer="B"     # Contents scatter across groups
    )


if __name__ == "__main__":
    answer = get_reference_answer()
    print(f"Reference answer: {answer}")
