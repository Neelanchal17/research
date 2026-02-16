#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 3: Free Space Management

Answer Derivation:
    Bitmaps allow efficient allocation of contiguous blocks by scanning for consecutive 0 bits. With a free list, finding contiguous blocks requires traversing the list and tracking adjacent entries. Benefits of bitmap:
    - O(1) space per block (1 bit)
    - Easy to find contiguous regions
    - Efficient for sequential scanning
    The trade-off is that a free list has O(1) allocation of any free block.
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
