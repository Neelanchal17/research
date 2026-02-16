#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 9: Link Count

Answer Derivation:
    A new directory starts with link count 2:
    1. The entry in its parent directory (e.g., parent/newdir)
    2. The "." entry inside the directory itself (newdir/.)
    
    Each subdirectory created inside adds 1 to the count (because of ".." entries pointing back). The ".." entry points to the parent's inode.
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
