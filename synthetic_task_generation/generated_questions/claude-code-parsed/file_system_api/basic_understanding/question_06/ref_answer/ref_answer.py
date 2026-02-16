#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 6: Hard Links vs Symbolic Links

Answer Derivation:
    The key difference is in how they reference files:
    - Hard links are additional directory entries that point directly to the same inode as the original file. All hard links are equal - there is no "original" file.
    - Symbolic links are special files that store a pathname (string) pointing to another file or directory.

    Option A is incorrect: Hard links cannot span file systems (since inodes are local to a file system), but symbolic links can.
    Option B is incorrect: Deleting the original pathname does not affect other hard links (the file persists until all hard links are removed), but it does break symbolic links (dangling symlink).
    Option D is incorrect: Hard links increment the reference count, not symbolic links.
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
