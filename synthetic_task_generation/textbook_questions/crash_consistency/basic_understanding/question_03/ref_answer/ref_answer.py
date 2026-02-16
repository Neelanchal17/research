#!/usr/bin/env python3
"""
Reference answer for: FSCK Orphan Inode Corruption Answer Derivation: Running fsck.py -S 3 -c shows: CORRUPTION::INODE 11 orphan Running fsck.py -S 19 -c shows: CORRUPTION::INODE 0 points to dead block 15 -S 3 creates an orphan file inode (inode 11 marked as allocated but unreferenced) -S 19 creates a different corruption - directory pointing to wrong block
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """With -S 3: CORRUPTION::INODE 11 orphan
This creates an orphan file inode. Inode 11 appears in the inode list as [f a:-1 r:1] (a file with no data, refcount 1), but no directory entry points to it. The inode is allocated but unreachable. With -S 19: CORRUPTION::INODE 0 points to dead block 15
This is a different type of corruption - the root directory's inode (0) has its address pointer changed to point to block 15, which is not the correct data block for the root directory. The difference between orphan corruptions (like -S 3):
- Orphan inodes are allocated (marked in inode bitmap) but have no directory entry referencing them
- They waste resources (inode space, and possibly data blocks if they contain data)
- File orphans (type 'f') and directory orphans (type 'd') can both occur To detect orphan inodes:
1. Traverse all directories starting from root
2. Build a set of all referenced inode numbers
3. Compare with inodes marked as allocated in the inode bitmap
4. Any allocated inode not in the referenced set is an orphan To fix orphan inodes:
- If the orphan has no data (a:-1), simply free the inode
- If the orphan has data, move it to "lost+found" directory for manual inspection
- Update the inode bitmap to reflect the freed inode"""


if __name__ == "__main__":
    print(get_reference_answer())
