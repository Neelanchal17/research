#!/usr/bin/env python3
"""
Reference answer for: FFS Filespan Metric Analysis

Filespan measures how spread out a file is on disk.
Higher -L values reduce filespan by keeping files concentrated.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> Response_structure:
    """Return the reference answer."""
    return Response_structure(
        question_1_answer="B",    # Maximum distance between blocks
        question_2_answer="B",    # File spread across 10 groups
        question_3_answer=372,    # 373 - 1 = 372
        question_4_answer=1,      # 40 blocks fits in 1 group with L=100
        question_5_answer="B",    # Higher L = lower filespan
        question_6_answer=True,   # Smaller filespan = better performance
        question_7_answer=215     # 5 * 40 + 15 = 215
    )


if __name__ == "__main__":
    answer = get_reference_answer()
    print(f"Reference answer: {answer}")
