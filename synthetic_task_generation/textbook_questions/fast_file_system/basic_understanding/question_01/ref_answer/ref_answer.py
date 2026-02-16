#!/usr/bin/env python3
"""
Reference answer for: FFS Large File Exception Analysis with L=4 Answer Derivation: With -L 4 (large file exception = 4), file /a (40 blocks) is spread across all 10 groups. The allocation places 4 blocks in each group before moving to the next, resulting in 4 blocks per group across all 10 groups. The inode for /a is in group 0 (same as root directory), and data blocks are distributed: 4 blocks in group 0, 4 in group 1, ..., 4 in group 9.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """With -L 4, file /a (40 blocks) is spread across all 10 groups with 4 blocks per group. 1. Data allocation: 4 blocks are placed in each group before moving to the next group. 2. Blocks per group: Exactly 4 blocks per group (due to the -L 4 large file exception). 3. Groups containing /a's data: - Group 0: inode + 4 data blocks (blocks 0-3) - Group 1: 4 data blocks (blocks 4-7) - Group 2: 4 data blocks (blocks 8-11) - Group 3: 4 data blocks (blocks 12-15) - Group 4: 4 data blocks (blocks 16-19) - Group 5: 4 data blocks (blocks 20-23) - Group 6: 4 data blocks (blocks 24-27) - Group 7: 4 data blocks (blocks 28-31) - Group 8: 4 data blocks (blocks 32-35) - Group 9: 4 data blocks (blocks 36-39) The large file exception prevents /a from filling group 0, preserving locality for other files."""


if __name__ == "__main__":
    print(get_reference_answer())
