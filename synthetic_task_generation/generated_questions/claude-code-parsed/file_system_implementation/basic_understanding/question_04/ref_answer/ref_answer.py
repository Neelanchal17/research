#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 4: Multi-Level Index

Answer Derivation:
    Multi-level indexing supports both small and large files efficiently:
    - Small files (most common): Use only direct pointers, fast access
    - Medium files: Use indirect pointer (one extra read)
    - Large files: Use double/triple indirect (multiple reads but supports huge files)
    
    This design keeps the inode small while supporting very large files. Direct pointers handle the common case efficiently.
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
