#!/usr/bin/env python3
"""
Reference answer for: FFS Dirspan Metric Analysis

Dirspan measures the spread of files within a directory.
FFS achieves good dirspan by placing files in the same group as their parent.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> Response_structure:
    """Return the reference answer."""
    return Response_structure(
        question_1_answer="B",    # Maximum distance between blocks
        question_2_answer="/j",   # Smallest dirspan (20)
        question_3_answer="B",    # Reduces seek time
        question_4_answer=True,   # FFS achieves good dirspan via placement
        question_5_answer="C"     # Would increase to 300+
    )


if __name__ == "__main__":
    answer = get_reference_answer()
    print(f"Reference answer: {answer}")
