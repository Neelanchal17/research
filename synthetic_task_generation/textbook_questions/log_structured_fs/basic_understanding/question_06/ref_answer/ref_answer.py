#!/usr/bin/env python3
"""
Reference answer for: LFS Simulator: Single Write vs Multiple Writes and Buffering This question compares batched writes vs individual writes and their impact on LFS.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """Running: ./lfs.py -o -L c,/foo:w,/foo,0,4 **Key differences from 4 separate writes:** **Single write (this question):**
- 4 data blocks written together
- Only 1 new inode written (with all 4 pointers set)
- Only 1 new imap chunk written
- Far fewer total blocks on disk
- Almost all blocks are live **Four separate writes (previous question):**
- 4 data blocks written (same)
- 4 inode versions written (3 become dead)
- 4 imap chunks written (3 become dead)
- Many more total blocks on disk
- Many dead blocks (garbage) **Importance of buffering:**
This demonstrates why real LFS implementations buffer writes in memory: 1. **Reduced metadata overhead**: One inode update per batch instead of per block
2. **Less garbage**: Fewer dead inode/imap versions to collect
3. **Better write efficiency**: Sequential writes of larger amounts of data
4. **Lower garbage collection cost**: Less space to reclaim The real LFS accumulates writes in a memory segment (typically several MB) before flushing to disk, achieving the benefits of batched writes shown here. Without buffering, LFS would create excessive garbage from metadata updates."""


if __name__ == "__main__":
    print(get_reference_answer())
