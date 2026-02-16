#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 12: Large File Handling

Answer Derivation:
    FFS balances two goals: keeping related data together (locality) and preventing any single file from monopolizing a cylinder group. For large files:
    - First ~48KB (direct blocks) stays in the inode's cylinder group
    - After that, allocate large chunks (~1MB) in different cylinder groups
    - Each chunk is contiguous within its cylinder group

    This prevents a large file from filling one cylinder group and forcing other files' data far from their inodes. The large chunk size ensures good sequential performance within each chunk while maintaining overall fairness. This is a key insight: locality matters, but so does sharing resources.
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
