#!/usr/bin/env python3
"""
Reference answer for: LFS Simulator: File Size and Sparse Files This question explores how inode size field works and sparse file creation.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """**First command: ./lfs.py -L c,/foo:w,/foo,0,1**
- Creates file /foo
- Writes 1 block at offset 0
- Resulting inode: type=reg, size=1, refs=1, pointers=[block_addr, -1, -1, -1, -1, -1, -1, -1]
- File size = 1 block **Second command: ./lfs.py -L c,/foo:w,/foo,7,1**
- Creates file /foo
- Writes 1 block at offset 7 (the last possible offset, since inodes have 8 pointers: 0-7)
- Resulting inode: type=reg, size=8, refs=1, pointers=[-1, -1, -1, -1, -1, -1, -1, block_addr]
- File size = 8 blocks (logical size) **Key differences:** 1. **Size field**: The first file has size=1, the second has size=8, even though both have only 1 actual data block written. 2. **Pointer array**: First file has data pointer at position 0, second has it at position 7 with positions 0-6 empty (-1). 3. **Sparse file**: The second command creates a sparse file - the logical file size (8 blocks) is larger than the actual data stored (1 block). **Understanding the size field:**
- The inode's size field reflects the logical file size (offset + length of last write)
- Size = max(offset + blocks_written) across all writes
- Empty slots (-1) in the pointer array represent "holes" in sparse files
- Reading from holes returns zeros without consuming actual disk space This demonstrates that file size is logical, not physical, and LFS supports sparse files."""


if __name__ == "__main__":
    print(get_reference_answer())
