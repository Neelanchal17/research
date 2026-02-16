#!/usr/bin/env python3
"""
Reference answer for: Computing Disk Access Times Answer Derivation: Using the disk.py simulator with default settings: - 3 tracks, 12 blocks per track - Seek speed: 1 (40 time units per track) - Rotation speed: 1 degree per time unit - Each block spans 30 degrees - Head starts at track 0, angle 0 (block 6 just passed) For -a 0: Block 0 is at angle 180, head at 0, so rotate 165 degrees (block starts at 165) For -a 6: Block 6 just passed (at angle 0), need almost full rotation (345) For -a 30: Need to seek 2 tracks (80 time units), then rotate to block 30 For -a 7,30,8: FIFO order, includes track changes For -a 10,11,12,13: Sequential on outer, then track change to middle
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """For -a 0: Seek=0, Rotate=165, Transfer=30, Total=195 For -a 6: Seek=0, Rotate=345, Transfer=30, Total=375 For -a 30: Seek=80, Rotate=190, Transfer=30, Total=300 For -a 7,30,8:
- Block 7: Seek=0, Rotate=15, Transfer=30, Total=45
- Block 30: Seek=80, Rotate=220, Transfer=30, Total=330
- Block 8: Seek=80, Rotate=310, Transfer=30, Total=420
Total time: 795 For -a 10,11,12,13:
- Block 10: Seek=0, Rotate=105, Transfer=30
- Block 11: Seek=0, Rotate=0, Transfer=30
- Block 12: Seek=40, Rotate=320, Transfer=30
- Block 13: Seek=0, Rotate=0, Transfer=30
Total time: ~585"""


if __name__ == "__main__":
    print(get_reference_answer())
