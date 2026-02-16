#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 5: Large File Exception

Answer Derivation:
    FFS implements a large-file exception policy where, after placing some number of blocks in the first cylinder group (e.g., 12 direct blocks worth), it moves to a different cylinder group for subsequent chunks of the file. This prevents a single large file from consuming all the space in one cylinder group, which would force other files in that directory to be placed far away. The policy spreads large files across groups while still keeping the first chunk near the inode and directory. Since large files are typically accessed sequentially, the overhead of crossing cylinder group boundaries is amortized over many block transfers.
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
