#!/usr/bin/env python3
"""
Reference answer for: Limited Data Blocks Answer Derivation: Running vsfs.py with -d 2 (only 2 data blocks) for many requests shows that the file system becomes dominated by empty files since they don't require data blocks. mkdir() and write() operations fail frequently because they require data block allocation.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """With only 2 data blocks (one for root directory, one available): Types of files that end up in the file system:
- Empty files (created with creat()) dominate
- Empty files only need an inode, no data block
- At most one file with data OR one subdirectory can exist
- Hard links to existing files work (share the same inode) Operations that FAIL:
1. mkdir() - requires a data block for . and .. entries - Only one mkdir() can succeed (uses the single free block) - All subsequent mkdir() calls fail 2. write()/append - requires a data block for file contents - Only one file can have data - All subsequent writes to other files fail - A file with data cannot grow beyond one block Operations that SUCCEED:
1. creat() - creates empty file, only needs an inode
2. link() - shares existing inode, no new blocks needed
3. unlink() - always works, may free data blocks for reuse Final file system state:
- Root directory (block 0)
- Many empty files (inodes only, no data blocks)
- At most one directory OR one file with data (block 1)
- The system is heavily constrained by data blocks, not inodes"""


if __name__ == "__main__":
    print(get_reference_answer())
