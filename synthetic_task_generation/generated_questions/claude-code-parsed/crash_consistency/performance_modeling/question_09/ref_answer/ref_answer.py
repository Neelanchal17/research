#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 09: Soft Updates Dependency Depth

Answer Derivation:
    Formulas from code:
    - inode_bitmap_level = 1
    - block_bitmap_level = 1
    - inode_init_level = 1 + 1 = 2
    - data_write_level = 1 + 1 = 2
    - inode_pointers_level = max(2, 2) + 1 = 3
    - dir_entry_level = 3 + 1 = 4
    - parent_update_level = 4 + 1 = 5
    - max_chain_length = 5
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return "5"

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))


if __name__ == "__main__":
    print(get_reference_answer())
