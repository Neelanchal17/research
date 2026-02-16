#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 8: Directory Operations

Answer Derivation:
    The correct sequence for iterating through directory entries is:
    1. opendir(path): Opens a directory stream and returns a DIR pointer
    2. readdir(dirp): Called repeatedly in a loop, returns the next directory entry (struct dirent) until NULL (end of directory)
    3. closedir(dirp): Closes the directory stream and frees resources

    Option A is wrong because mkdir() creates a directory, not opens one.
    Option C uses generic file I/O calls which do not properly parse directory entry structures.
    Option D uses stat() which retrieves file metadata, not opens a directory, and rmdir() removes directories.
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
