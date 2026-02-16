#!/usr/bin/env python3
"""
Reference answer for: FSCK Orphan Directory with No Data Answer Derivation: Running fsck.py -S 10 -c shows: CORRUPTION::INODE 1 orphan Creates orphan directory inode 1 with [d a:-1 r:1]
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """With -S 10: CORRUPTION::INODE 1 orphan The corruption creates an orphan directory inode at position 1:
- Inode 1 shows [d a:-1 r:1]
- Type: 'd' (directory)
- Address: -1 (no data block - empty directory)
- Reference count: 1 (but no parent directory references it) Redundancy in the file system that helps repair: 1. Inode bitmap vs Directory traversal: - Bitmap says inode 1 is allocated - Directory scan shows no entry points to inode 1 - This mismatch reveals the inconsistency - Redundancy: allocation state is recorded in bitmap AND implied by directory references 2. Reference count vs Actual references: - Inode 1 has refcnt=1 - Actual references from directories: 0 - This mismatch is another consistency check - Redundancy: refcount stored in inode AND can be computed by scanning 3. For directories with data, additional redundancy: - '.' entry points to self (verifiable) - '..' entry points to parent (can verify parent-child relationship) - These don't help here since a:-1 (no directory block) Repair strategy using redundancy:
- Trust directory entries (source of truth for namespace)
- Compute actual references by scanning all directories
- Compare with bitmap and refcount
- For mismatches, update bitmap/refcount to match actual state
- Free inode 1 since nothing references it No data is lost because a:-1 means the directory had no contents.
The redundancy between bitmaps and actual usage enables both detection and automatic repair."""


if __name__ == "__main__":
    print(get_reference_answer())
