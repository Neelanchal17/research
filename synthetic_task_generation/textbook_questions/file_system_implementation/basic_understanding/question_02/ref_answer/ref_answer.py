#!/usr/bin/env python3
"""
Reference answer for: Understanding Allocation Algorithms Answer Derivation: Running the vsfs.py simulator with -r flag and seeds 21, 22, 23, 24 reveals the allocation patterns. By examining the bitmap.alloc() method in the code, we can see it iterates from index 0 and returns the first free slot, implementing a first-fit allocation strategy.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """By observing the allocation patterns with the -r flag across multiple seeds: Inode Allocation Algorithm:
- Uses a first-fit (sequential) allocation policy
- Scans the inode bitmap from index 0 to find the first free inode
- Always allocates the lowest-numbered available inode
- When inodes are freed and reallocated, the lowest free inode is chosen Data Block Allocation Algorithm:
- Uses the same first-fit (sequential) allocation policy
- Scans the data bitmap from index 0 to find the first free block
- Block 0 is reserved for root directory, so allocations typically start at block 1
- When blocks are freed and reallocated, the lowest free block is chosen Key Observations:
- Both allocators prefer lower-numbered (earlier) blocks/inodes
- This is a simple O(n) allocation strategy
- No locality considerations - related data may not be placed together
- Can lead to fragmentation over time as files are created and deleted The allocation preference for lower-numbered blocks is clearly visible when:
1. Multiple files are created sequentially (inodes 1, 2, 3, ...)
2. A file is deleted and a new one created (reuses the freed lower inode)
3. Data is written to files (blocks allocated in order: 1, 2, 3, ...)"""


if __name__ == "__main__":
    print(get_reference_answer())
