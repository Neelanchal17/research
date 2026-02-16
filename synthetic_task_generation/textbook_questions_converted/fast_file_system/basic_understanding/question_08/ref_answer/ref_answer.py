#!/usr/bin/env python3
"""
Reference answer for: FFS File Fragmentation Analysis

Fragmentation causes blocks to be interleaved with other files,
requiring seeks even within the same cylinder group.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> Response_structure:
    """Return the reference answer."""
    return Response_structure(
        question_1_answer="B",    # Blocks fill gaps, interleaved
        question_2_answer=False,  # NOT contiguous
        question_3_answer="B",    # Disk head seeks back and forth
        question_4_answer=8,      # 5th block at position 8
        question_5_answer="B"     # Seeking within group takes time
    )


if __name__ == "__main__":
    answer = get_reference_answer()
    print(f"Reference answer: {answer}")
