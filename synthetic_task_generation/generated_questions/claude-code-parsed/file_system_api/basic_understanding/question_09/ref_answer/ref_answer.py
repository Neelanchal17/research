#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 9: stat() and Inode Metadata

Answer Derivation:
    The inode contains metadata about a file but NOT the filename. The stat() structure includes:
    - st_size: File size in bytes (option A)
    - st_nlink: Number of hard links (option B)
    - st_mode: File type and permissions (option D)
    - st_uid, st_gid: Owner and group IDs
    - st_atime, st_mtime, st_ctime: Access, modification, and change times
    - st_ino: Inode number
    - st_dev: Device ID
    - st_blocks: Number of blocks allocated

    The filename is stored in the directory entry (dentry), not in the inode. This separation allows multiple hard links (different names in different directories) to point to the same inode.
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
