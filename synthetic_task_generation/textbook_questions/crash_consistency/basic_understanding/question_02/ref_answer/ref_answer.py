#!/usr/bin/env python3
"""
Reference answer for: FSCK Reference Count Corruption Answer Derivation: Running fsck.py -S 1 -c shows: CORRUPTION::INODE 3 refcnt decreased The inode 3 has its reference count changed from 1 to 0, but it is still referenced by a directory entry. This creates an inconsistency.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """With -S 1, the corruption is: INODE 3 refcnt decreased (from 1 to 0). The inconsistency is a reference count mismatch: inode 3 is a file that is still referenced by a directory entry (in the /i directory under inode 15), but its reference count has been corrupted to 0. Detection method:
- Traverse all directories starting from root
- Count how many directory entries point to each inode
- Compare this actual count with the stored reference count in each inode
- If they don't match, there's an inconsistency Repair method:
- Trust the directory entries (they represent the actual links)
- Update the inode's reference count to match the actual number of directory entries pointing to it
- In this case, set inode 3's refcnt back to 1 The key insight is that directory entries are the source of truth for reference counts. If a file appears in a directory, the reference count must reflect that. The repair tool should count actual references and fix any mismatches."""


if __name__ == "__main__":
    print(get_reference_answer())
