#!/usr/bin/env python3
"""
Reference answer for: LFS Simulator: File Creation vs Directory Creation This question compares file and directory creation in LFS.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """**File creation: ./lfs.py -L c,/foo**
Creates: root dir data, root inode, file inode (type: reg, size: 0, refs: 1), imap **Directory creation: ./lfs.py -L d,/foo**
Creates: root dir data, root inode, new dir data (with . and ..), dir inode (type: dir, size: 1, refs: 2), imap **Similarities:**
- Both update the parent directory to add the new name
- Both create a new inode for the new entity
- Both update the imap chunk
- Both follow the same log-structured approach **Differences:**
1. **Inode type**: "reg" for file vs "dir" for directory
2. **Initial size**: 0 for empty file vs 1 for directory (has . and .. entries)
3. **Reference count**: 1 for file vs 2 for directory (directory has . entry pointing to itself)
4. **Parent refs**: Parent refs unchanged for file creation, but incremented for directory (due to .. entry)
5. **Data block**: No initial data block for file vs one data block for directory entries
6. **Total blocks written**: 4 for file vs 5 for directory (extra dir data block)"""


if __name__ == "__main__":
    print(get_reference_answer())
