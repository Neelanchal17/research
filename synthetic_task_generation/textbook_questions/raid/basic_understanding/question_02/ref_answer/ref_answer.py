#!/usr/bin/env python3
"""
Reference answer for: Effect of Chunk Size on RAID Mappings Answer Derivation: Chunk size determines how many consecutive blocks go to the same disk. Larger chunks = less parallelism but lower positioning overhead. Smaller chunks = more parallelism but higher positioning overhead.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """With larger chunk sizes, more consecutive blocks map to the same disk before rotating to the next disk. The mapping formulas become: For chunk size C (in blocks):
- Chunk number = block_address / C
- Disk = chunk_number % number_of_disks
- Offset = (chunk_number / number_of_disks) * C + (block_address % C) Effects of varying chunk size:
1. Smaller chunks (e.g., 4K = 1 block): Maximum parallelism for sequential I/O, each block goes to a different disk in round-robin fashion
2. Larger chunks (e.g., 16K = 4 blocks): Multiple consecutive blocks go to the same disk before rotating, reducing seek overhead but also reducing parallelism for single large requests For example, with 4 disks and chunk size 4K:
- Block 0 -> Disk 0, Block 1 -> Disk 1, Block 2 -> Disk 2, Block 3 -> Disk 3 With 4 disks and chunk size 16K (4 blocks):
- Blocks 0-3 -> Disk 0, Blocks 4-7 -> Disk 1, Blocks 8-11 -> Disk 2, Blocks 12-15 -> Disk 3 The chunk size represents a tradeoff between parallelism and positioning time overhead."""


if __name__ == "__main__":
    print(get_reference_answer())
