#!/usr/bin/env python3
"""
Reference answer for: LFS Simulator: Predicting Final State from Commands This question tests the ability to predict disk state from a sequence of LFS operations.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """To predict the final file system state from commands, track these elements for each operation: **Starting state (always):**
- Block 0: Checkpoint region pointing to imap at block 3
- Block 1: Root directory data ([., 0] [.., 0])
- Block 2: Root inode (type: dir, size: 1, refs: 2, ptr: 1)
- Block 3: Imap chunk (inode 0 -> block 2) **For each file create (c,/filename):**
- New root dir data block (with new entry)
- New root inode (same type/size, updated pointer)
- New file inode (type: reg, size: 0, refs: 1, no data pointers)
- New imap chunk (mapping both root and new file inodes)
- Checkpoint updated to point to new imap **For each write (w,/filename,offset,size):**
- N data blocks (where N = size parameter)
- New file inode (updated size = offset + size, pointers to data)
- New imap chunk
- Checkpoint update **For each directory create (d,/dirname):**
- New root dir data block
- New root inode (refs incremented)
- New dir data block ([., new_inum] [.., 0])
- New dir inode (type: dir, size: 1, refs: 2)
- Imap updates **Tracking liveness:**
- Only the most recent versions of inodes/data are live
- Earlier versions become dead (garbage)
- The checkpoint always points to current imap locations Run without -F to verify predictions."""


if __name__ == "__main__":
    print(get_reference_answer())
