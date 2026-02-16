#!/usr/bin/env python3
"""
Reference answer for: Garbage Collection Necessity Answer Derivation:
- Without GC, log-structured SSD will run out of free blocks
- Even with dead pages (from overwrites), space cannot be reclaimed
- Default 12 blocks * 10 pages = 120 pages total
- Once all blocks are "in use", writes fail with "device full"
- Demonstrates why GC is essential for log-structured SSDs
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """Running `python ssd.py -T log -n 1000` without garbage collection will eventually cause writes to fail. With 12 blocks (default) and 10 pages per block, there are 120 physical pages total. As writes accumulate, blocks fill up sequentially. Once all blocks are in use (blocks_in_use reaches num_blocks), new writes cannot find free blocks and will fail with "failure: device full". The sequence of events:
1. Writes fill block 0 (pages 0-9)
2. Writes continue to block 1, 2, etc.
3. Even if logical addresses are rewritten (creating dead pages), no space is reclaimed
4. Eventually all 12 blocks are marked as "in use"
5. Subsequent writes fail because get_cursor() returns -1 Using -C -F shows this progression: blocks fill up, dead pages accumulate (pages that are 'v' but not '+' in Live row), but no cleaning happens. The SSD becomes full despite having reclaimable space, demonstrating why garbage collection is essential for log-structured SSDs to function with realistic workloads."""


if __name__ == "__main__":
    print(get_reference_answer())
