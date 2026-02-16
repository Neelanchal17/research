#!/usr/bin/env python3
"""
Reference answer for: FSCK Directory Entry Name Corruption Answer Derivation: Running fsck.py -S 9 -c shows: CORRUPTION::INODE 15 with directory [('.', 15), ('..', 0), ('l', 6), ('q', 8), ('j', 3), ('c', 9)]: entry ('l', 6) altered to refer to different name (i)
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """With -S 9: Directory entry name corruption in inode 15's directory.
The entry ('l', 6) was changed to ('i', 6) - the name changed from 'l' to 'i', but the inode pointer (6) remained the same. The corruption:
- Original: directory entry mapped name 'l' to inode 6
- After corruption: directory entry maps name 'i' to inode 6
- The file (inode 6 and its data) is intact, only the name is wrong What a check-and-repair tool should trust: Trust the inode number (structural information):
- Inode 6 is still valid and allocated
- The pointer correctly identifies an existing file/directory
- Structural consistency can be verified (bitmap vs inode) Cannot trust or recover the name:
- File names are not stored redundantly
- No checksum or backup of directory entry names
- The original name 'l' is permanently lost unless there's a backup Repair options:
1. Leave as-is (file accessible under wrong name 'i')
2. Rename to generic name like "recovered_inode_6"
3. If inode 6 has other hard links, check if any have correct names
4. Flag for manual review - user may remember the original name
5. Check backup metadata if available Key insight: File systems prioritize structural integrity (inodes, blocks, bitmaps) over semantic integrity (names). Names are single-point-of-failure and cannot be automatically recovered."""


if __name__ == "__main__":
    print(get_reference_answer())
