#!/usr/bin/env python3
"""
Reference answer for: FSCK Inode Type Corruption Answer Derivation: Running fsck.py -S 16 -c shows: CORRUPTION::INODE 12 was type file, now dir Running fsck.py -S 20 -c shows: CORRUPTION::INODE 6 was type file, now dir (Note: The message says "file, now dir" but inode 6 was actually a directory changed to file)
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """With -S 16: CORRUPTION::INODE 12 was type file, now dir
File inode 12 has its type changed from 'f' to 'd'.
- Original: [f a:-1 r:2] (file, no data, refcount 2)
- Corrupted: [d a:-1 r:2] (directory, no data, refcount 2)
- Since a:-1 (no data block), cannot examine contents to determine correct type With -S 20: CORRUPTION::INODE 6 was type file, now dir
Directory inode 6 has its type flipped from 'd' to 'f'.
- Original: [d a:4 r:3] (directory pointing to block 4)
- Corrupted: [f a:4 r:3] (file pointing to block 4)
- Block 4 contains: [(.,6) (..,15) (t,10)] - clearly directory data How the repair tool should fix: 1. For inodes with data blocks: - Examine the data block contents - If contents parse as valid directory entries (with . and ..), type should be 'd' - The . entry should point to self, .. to parent - If contents don't match directory format, assume type 'f' 2. For -S 20 specifically: - Block 4 contains valid directory entries - The . entry (.,6) correctly references inode 6 - The .. entry points to parent (15) - Clearly this should be type 'd' - restore it 3. For inodes without data (a:-1): - Cannot determine correct type from contents - Check parent directory:
        if parent treats this as a subdirectory (with ..), type is 'd' - Reference count can hint: directories typically have refcnt >= 2 (from . and parent) - If uncertain, flag for manual review 4. Consistency checks: - If type is 'd', refcount should match: 2 + number of subdirectories - Parent's reference implies expected type - If another directory's '..' points here, this must be a directory Key insight: Data block contents provide strong evidence of correct type. Directory blocks have recognizable structure (name,inode tuples with . and ..)."""


if __name__ == "__main__":
    print(get_reference_answer())
