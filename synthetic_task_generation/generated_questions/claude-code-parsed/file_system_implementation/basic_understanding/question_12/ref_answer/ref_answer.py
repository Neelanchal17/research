#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 12: File Deletion Process

Answer Derivation:
    File deletion does NOT zero out data blocks for performance reasons. The steps are:
    1. Remove directory entry (name → inode mapping)
    2. Decrement inode link count
    3. If link count reaches 0 and no open file handles:
       - Mark inode as free in inode bitmap
       - Mark data blocks as free in data bitmap
       - (Data still physically present until overwritten)
    
    This is why "deleted" data can sometimes be recovered - the blocks aren't actually erased.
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
