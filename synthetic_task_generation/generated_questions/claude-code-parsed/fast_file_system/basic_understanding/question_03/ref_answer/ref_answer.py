#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 3: Directory Placement Policy

Answer Derivation:
    FFS uses a directory placement policy designed to balance directories across cylinder groups. When creating a new directory, FFS looks for a cylinder group that has a low number of allocated directories and a high number of free inodes. This policy spreads directories across the disk, which helps distribute the files within those directories across different cylinder groups. This balancing prevents any single cylinder group from becoming overloaded and ensures that files in different directories are likely to be in different groups, leaving room for each directory's files to grow within their respective groups.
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
