#!/usr/bin/env python3
"""
Reference answer for: FSCK Orphan File with No Data Answer Derivation: Running fsck.py -S 15 -c shows: CORRUPTION::INODE 1 orphan Creates orphan file inode 1 with [f a:-1 r:1]
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """With -S 15: CORRUPTION::INODE 1 orphan The corruption creates an orphan file inode at position 1:
- Inode 1 shows [f a:-1 r:1] in the inode table
- Type: 'f' (file)
- Address: -1 (no data block allocated)
- Reference count: 1 (but no directory actually references it) What a repair tool can do: 1. Detection: - Traverse all directories starting from root - Build a set of all referenced inode numbers - Compare with inodes marked as allocated in the bitmap - Inode 1 is allocated but not in the referenced set = orphan 2. Repair: - Since a:-1 (no data block), simply free the inode - Clear inode 1's entry in the inode bitmap - Set inode 1's type to 'free' - No data block to deallocate 3. Alternative (if file had data): - Create an entry in lost+found directory - Name it something like "inode_1" or "#1" - User can examine and decide what to do Data loss assessment:
- ZERO data is lost
- The orphan file was empty (a:-1 means no data block)
- Only the wasted inode slot is reclaimed
- If this were an orphan WITH data (a:X where X >= 0), that data would be lost if we simply freed the inode
- For orphans with data, lost+found recovery preserves the data This is the simplest orphan repair scenario - empty file, easy cleanup, no data loss."""


if __name__ == "__main__":
    print(get_reference_answer())
