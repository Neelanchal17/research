#!/usr/bin/env python3
"""
Reference answer for: Limited Inodes Answer Derivation: Running vsfs.py with very few inodes (e.g., -i 2) shows that creat() and mkdir() fail quickly, while link() succeeds because it shares existing inodes. The final state has few files but potentially many hard links to them.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """With very few inodes (e.g., 2 - one for root, one available): Operations that SUCCEED:
1. link() - creates hard link to existing file - No new inode needed (shares existing inode) - Only increments reference count - Many links can point to the same file 2. write()/append - writes data to existing file - Uses file's existing inode - Only needs a data block (if available) 3. unlink() - removes file or link - Always succeeds - Frees inode when refcnt reaches 0 Operations that FAIL:
1. creat() - requires a new inode - Only one file can be created - Subsequent creat() fails with "no inodes left" 2. mkdir() - requires a new inode - Only one directory can be created - Subsequent mkdir() fails with "no inodes left" Final file system state:
- Root directory (inode 0)
- One file OR one subdirectory (inode 1)
- Many hard links possible (all sharing the same inode)
- The single file may have data written to it
- Constrained by inodes, not data blocks
- Many data blocks likely unused due to inode shortage Key insight: Unlike data block constraints (Question 3), inode constraints
limit the NUMBER of distinct files, but hard links provide a workaround
for creating multiple directory entries pointing to the same content."""


if __name__ == "__main__":
    print(get_reference_answer())
