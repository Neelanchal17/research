#!/usr/bin/env python3
"""
Reference answer for: LFS Simulator: Intermediate State Updates This question helps students understand the disk updates for each LFS operation
by using the -i flag to show intermediate state changes.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """Running with the -i (intermediate) flag shows the disk state changes after each command, making it much easier to understand what happened: **For a file creation (c,/filename):**
- A new directory data block is written (with the new filename entry)
- A new parent directory inode is written (pointing to new dir block)
- A new file inode is written (type: reg, size: 0, refs: 1)
- A new imap chunk is written (mapping both inodes)
- The checkpoint region is updated **For a file write (w,/filename,offset,size):**
- Data block(s) are written with the file contents
- A new version of the file inode is written (updated size and pointers)
- A new imap chunk is written (with updated inode location)
- The checkpoint region is updated **For a directory creation (d,/dirname):**
- A new directory data block in parent (with dirname entry)
- A new parent directory inode
- A new directory data block for the new dir (with . and .. entries)
- A new directory inode (type: dir, size: 1, refs: 2)
- Imap chunk updates **For a file deletion (r,/filename):**
- Updated directory data block (entry removed)
- Updated parent directory inode
- If refs > 1, updated file inode with decremented refs
- Imap chunk update Using -i with different seeds (-s 1, -s 2, etc.) provides practice with different command sequences, helping to build intuition about LFS disk layout patterns."""


if __name__ == "__main__":
    print(get_reference_answer())
