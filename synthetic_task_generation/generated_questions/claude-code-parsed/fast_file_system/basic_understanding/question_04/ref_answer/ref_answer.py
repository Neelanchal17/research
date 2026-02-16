#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 4: File Placement Policy

Answer Derivation:
    FFS places a new file's inode and data blocks in the same cylinder group as the parent directory. This policy ensures that files within the same directory are located near each other on disk. Since files in the same directory are often accessed together (e.g., compiling source files, listing directory contents), placing them in the same cylinder group reduces seek times for common access patterns. Additionally, having the inode close to the data blocks it references further reduces seek overhead when reading a file.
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
