#!/usr/bin/env python3
"""
Reference answer for: FFS Contiguous Allocation Policy

The -C flag enables contiguous allocation by skipping small gaps
and allocating in larger contiguous regions for better sequential performance.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> Response_structure:
    """Return the reference answer."""
    return Response_structure(
        question_1_answer="B",    # Skip regions with < n contiguous blocks
        question_2_answer=False,  # Single gaps are skipped, not filled
        question_3_answer=4,      # All 4 single-block gaps unfilled
        question_4_answer="B",    # Improves sequential read performance
        question_5_answer="A",    # May need different groups
        question_6_answer=True    # Better sequential performance
    )


if __name__ == "__main__":
    answer = get_reference_answer()
    print(f"Reference answer: {answer}")
