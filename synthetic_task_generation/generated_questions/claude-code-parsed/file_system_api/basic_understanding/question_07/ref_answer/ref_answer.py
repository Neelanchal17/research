#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 7: unlink() and Reference Counting

Answer Derivation:
    The file system uses reference counting to determine when to free a file resources. The inode maintains a link count (number of hard links) and the kernel tracks open file references. The file data blocks are only freed when BOTH conditions are met:
    1. The link count reaches zero (all hard links removed via unlink())
    2. No process has the file open (all file descriptors closed)

    After the third unlink(), the link count becomes zero, but since a process still has the file open, the data blocks persist. Only when that process closes the file (or terminates) will the file system reclaim the storage. This behavior allows processes to continue using a file even after it has been deleted from the directory structure.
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
