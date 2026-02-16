#!/usr/bin/env python3
"""
Reference answer for: FFS Large File Exception Analysis with L=30 Answer Derivation: With -L 30 (large file exception = 30), file /a (40 blocks) is concentrated in just 2 groups. Group 0 gets 30 blocks, and group 1 gets the remaining 10. This is much more concentrated than with -L 4 where all 10 groups are used.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """With -L 30, file /a (40 blocks) is concentrated in just 2 groups: 1. Allocation pattern: - Group 0: inode + 30 data blocks (the maximum allowed by -L 30) - Group 1: 10 remaining data blocks 2. Number of groups used: Only 2 groups (group 0 and group 1) 3. Difference from -L 4: - With -L 4: 10 groups used, 4 blocks per group (spread widely) - With -L 30: 2 groups used, 30+10 blocks (concentrated) The higher -L value keeps the file more contiguous, which is better for sequential
read performance of this file. However, it fills up group 0's data blocks almost
completely (30 of 30), leaving little room for other files that should be placed
near the root directory. This demonstrates the tradeoff: smaller -L spreads large files to preserve locality
for other files; larger -L keeps large files contiguous for better individual file
performance."""


if __name__ == "__main__":
    print(get_reference_answer())
