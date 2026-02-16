#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 5: Hard Links vs Symbolic Links

Answer Derivation:
    - Hard links share the same inode. The file data is only deleted when the link count reaches 0 (all hard links removed).
    - Symbolic links store a path string. If the target is deleted, the symlink becomes a "dangling" link pointing to a non-existent path.
    
    This is why hard links cannot span file systems (inode numbers are local) but symbolic links can.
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
