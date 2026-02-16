#!/usr/bin/env python3
"""
Reference answer for: FFS Directory Placement Policy with -A Flag

The -A 2 flag considers pairs of groups when placing directories,
improving locality when files overflow between groups.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> Response_structure:
    """Return the reference answer."""
    return Response_structure(
        question_1_answer="B",    # Considers pairs of consecutive groups
        question_2_answer=33,     # Decrease of ~33 points
        question_3_answer="C",    # Overflow goes to adjacent group
        question_4_answer=True,   # Directories spread, files in consecutive groups
        question_5_answer="B"     # Balances spreading and locality
    )


if __name__ == "__main__":
    answer = get_reference_answer()
    print(f"Reference answer: {answer}")
