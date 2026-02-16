#!/usr/bin/env python3
"""
Reference answer for: Tracing File System Operations Answer Derivation: Running the vsfs.py simulator with seeds 17, 18, 19, 20 shows different sequences of file system operations. By examining state changes, we can deduce which operation occurred based on: - Inode bitmap changes (allocation/deallocation) - Data bitmap changes (allocation/deallocation) - Inode field changes (type, address, reference count) - Directory entry changes (new entries, removed entries)
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """By examining the state changes, you can deduce the operations: creat() - Creates a new file:
- Inode bitmap: one new bit set to 1
- New inode appears with type 'f', address -1 (no data yet), refcnt 1
- Data bitmap: unchanged
- New directory entry (name, inum) added to parent directory mkdir() - Creates a new directory:
- Inode bitmap: one new bit set to 1
- New inode appears with type 'd', address pointing to new block, refcnt 2
- Data bitmap: one new bit set to 1 (for directory block with . and ..)
- New directory entry added to parent, parent's refcnt increases by 1 write()/append - Writes data to a file:
- Inode bitmap: unchanged
- Existing file inode's address changes from -1 to a block number
- Data bitmap: one new bit set to 1
- New data block contains the written data link() - Creates a hard link:
- Inode bitmap: unchanged
- Target inode's refcnt increases by 1
- Data bitmap: unchanged
- New directory entry pointing to existing inode unlink() - Removes a file or link:
- If refcnt was 1: inode freed, data block freed (if any)
- If refcnt > 1: only refcnt decremented
- Directory entry removed from parent directory
- For directories: parent's refcnt decreases by 1"""


if __name__ == "__main__":
    print(get_reference_answer())
