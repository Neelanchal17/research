#!/usr/bin/env python3
"""
Reference answer for: FFS Large File Exception Analysis with L=4

With -L 4 (large file exception = 4), file /a (40 blocks) is spread across all 10 groups.
The allocation places 4 blocks in each group before moving to the next.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> Response_structure:
    """Return the reference answer."""
    return Response_structure(
        question_1_answer="D",  # 10 groups (40 blocks / 4 blocks per group)
        question_2_answer=4,     # 4 blocks per group (the L value)
        question_3_answer="B",   # Prevent large file from filling single group
        question_4_answer=4      # 4 blocks in group 0
    )


if __name__ == "__main__":
    answer = get_reference_answer()
    print(f"Reference answer: {answer}")
