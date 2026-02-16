#!/usr/bin/env python3
"""
Reference answer for: FSCK File Inode Pointing to Dead Block Answer Derivation: Running fsck.py -S 6 -c shows: CORRUPTION::INODE 14 orphan Running fsck.py -S 13 -c shows: CORRUPTION::INODE 9 points to dead block 5
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """With -S 6: CORRUPTION::INODE 14 orphan
Creates an orphan directory inode 14 [d a:-1 r:1]. It's allocated in the inode bitmap but no directory entry points to it. Has no data block. With -S 13: CORRUPTION::INODE 9 points to dead block 5
File inode 9 (which originally pointed to block 8 containing data 'a') now points to block 5. Block 5 is not marked as allocated in the data bitmap, making it a "dead" block pointer. Key differences:
1. -S 6 is an orphan - the inode itself is unreferenced by any directory
2. -S 13 is a valid, referenced inode but with a corrupted data pointer
3. -S 6 has no data to lose (a:-1)
4. -S 13 potentially lost the original file data Repair tool actions: For orphan (-S 6):
- Scan directories to confirm no references exist
- Free the inode in the inode bitmap
- No data loss since no data block was allocated For dead block pointer (-S 13):
- Detect by checking if inode's address points to an allocated block
- Options: 1. If block 5 contains valid data, mark it as allocated in data bitmap 2. If block 5 is empty/garbage, set inode's address to -1 (truncate file) 3. The file entry in its parent directory remains but file is empty
- The original data at block 8 may still exist but is now orphaned The repair tool should prioritize consistency over data preservation - it's better to have a consistent file system with some data loss than an inconsistent one."""


if __name__ == "__main__":
    print(get_reference_answer())
