#!/usr/bin/env python3
"""
Reference answer for: FFS Large File Exception Analysis with L=30

With -L 30, file /a (40 blocks) is concentrated in just 2 groups:
- Group 0: 30 data blocks
- Group 1: 10 data blocks (remaining)
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> Response_structure:
    """Return the reference answer."""
    return Response_structure(
        question_1_answer=2,      # 2 groups used
        question_2_answer=30,     # 30 blocks in group 0
        question_3_answer=10,     # 10 blocks in group 1
        question_4_answer="B",    # Concentrated in fewer groups
        question_5_answer=False   # 40 blocks don't fit in one group with L=30
    )


if __name__ == "__main__":
    answer = get_reference_answer()
    print(f"Reference answer: {answer}")
