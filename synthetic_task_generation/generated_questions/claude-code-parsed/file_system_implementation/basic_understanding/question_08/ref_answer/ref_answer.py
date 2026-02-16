#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 8: File Allocation Methods

Answer Derivation:
    Contiguous allocation stores each file in consecutive blocks:
    - Advantages: Simple, excellent sequential performance
    - Disadvantages: External fragmentation (scattered free spaces), difficult to grow files
    
    Linked allocation chains blocks with pointers (no external fragmentation but poor random access).
    Indexed allocation uses index blocks (flexible but extra overhead).
    Extent-based is a compromise using runs of contiguous blocks.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return "C"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
