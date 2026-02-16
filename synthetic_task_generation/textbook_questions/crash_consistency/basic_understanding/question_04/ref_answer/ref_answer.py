#!/usr/bin/env python3
"""
Reference answer for: FSCK Directory Orphan Detection Answer Derivation: Running fsck.py -S 5 -c shows: CORRUPTION::INODE 4 orphan (directory type) Running fsck.py -S 38 -c shows: CORRUPTION::INODE 10 points to dead block 11 Running fsck.py -S 642 -c shows: CORRUPTION::INODE 8 points to dead block 11
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """With -S 5: CORRUPTION::INODE 4 orphan
Creates an orphan directory inode. Inode 4 appears as [d a:-1 r:1] - a directory type with no data block (a:-1).
- Detection: Easy - scan all directories, find allocated inodes not referenced
- Automatic fix: Easy - since a:-1 means no data block, simply free the inode
- No data is lost because the directory had no contents With -S 38: CORRUPTION::INODE 10 points to dead block 11
A directory inode now points to block 11, which is not allocated in the data bitmap.
- Detection: Check if inode's address points to an allocated data block
- The block is "dead" - marked as free but an inode points to it
- Harder to fix: The directory's actual data may be lost or overwritten
- Possible fixes: Mark the block as allocated if contents are valid, or clear the directory With -S 642: CORRUPTION::INODE 8 points to dead block 11
Similar corruption - directory inode 8 points to unallocated block 11.
- Detection: Same method - compare inode addresses with data bitmap
- Detectable by checking: (1) data bitmap vs address, (2) block contents for valid directory format
- Fix options: 1. If block 11 still contains valid directory data, mark it as allocated 2. If data is corrupted/overwritten, remove directory contents 3. Move the orphaned directory to lost+found 4. Update any parent directory references The key difference: Orphan with no data (a:-1) is trivially fixable. Orphan pointing to dead block may have recoverable or lost data depending on whether the block was reused."""


if __name__ == "__main__":
    print(get_reference_answer())
