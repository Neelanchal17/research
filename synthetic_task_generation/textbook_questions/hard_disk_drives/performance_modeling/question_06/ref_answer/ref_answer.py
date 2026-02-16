#!/usr/bin/env python3
"""
Reference answer for: Track Skew Answer Derivation: Problem: When seeking across tracks, disk rotates, causing the first block on the new track to pass by the head. Solution: Offset (skew) blocks on successive tracks to account for rotation during seek. Formula: skew = ceil((track_width / seek_speed) / block_angular_size) = ceil((40 / S) / 30)
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """Problem with -a 10,11,12,13:
- Sequential read across track boundary
- Seek takes 40 time units (with -S 1)
- Disk rotates 40 degrees during seek
- Block 12 passes by, requiring ~320 degree wait Solution with track skew:
- -S 1: skew = 2 (-o 2), seek=40, rotation=40 degrees
- -S 2: skew = 1 (-o 1), seek=20, rotation=20 degrees
- -S 4: skew = 1 (-o 1), seek=10, rotation=10 degrees Formula:
skew = ceil((track_width / seek_speed) / block_angular_size)
skew = ceil((40 / S) / 30) Faster seeks need less skew (disk rotates less during seek)."""


if __name__ == "__main__":
    print(get_reference_answer())
