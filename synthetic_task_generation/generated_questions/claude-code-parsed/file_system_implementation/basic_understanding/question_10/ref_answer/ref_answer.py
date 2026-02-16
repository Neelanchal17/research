#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 10: Path Traversal

Answer Derivation:
    Path traversal reads directories to resolve each component:
    1. Read root directory "/" to find "home" → get inode number
    2. Read "/home" directory to find "user" → get inode number
    3. Read "/home/user" directory to find "document.txt" → get file's inode number
    
    Then the file's inode is read separately. The question asks for directory reads specifically, which is 3. Each directory lookup requires reading the directory file and searching for the name.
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
