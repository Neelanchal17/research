#!/usr/bin/env python3
"""
Reference answer for: LFS Simulator: Multiple Writes and Block Liveness This question examines block liveness after multiple single-block writes.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """Running: ./lfs.py -L c,/foo:w,/foo,0,1:w,/foo,1,1:w,/foo,2,1:w,/foo,3,1 -o **Command sequence:**
1. c,/foo - Create file /foo
2. w,/foo,0,1 - Write 1 block at offset 0
3. w,/foo,1,1 - Write 1 block at offset 1
4. w,/foo,2,1 - Write 1 block at offset 2
5. w,/foo,3,1 - Write 1 block at offset 3 **Resulting disk layout and liveness:** Each write operation creates:
- A new data block (these remain live as they contain actual file data)
- A new version of the file inode (only the final version is live)
- A new imap chunk (only the final version is live) **Final live blocks:**
- Block 0: Checkpoint (always live)
- Latest root dir data block (live)
- Latest root inode (live)
- All 4 data blocks for /foo (live - at offsets 0,1,2,3)
- Latest /foo inode pointing to all 4 data blocks (live)
- Latest imap chunk (live) **Dead blocks:** All intermediate versions of the file inode and imap from each of the 4 write operations. This demonstrates why LFS needs garbage collection - 4 single-block writes created many dead inode/imap versions, even though no data was overwritten."""


if __name__ == "__main__":
    print(get_reference_answer())
