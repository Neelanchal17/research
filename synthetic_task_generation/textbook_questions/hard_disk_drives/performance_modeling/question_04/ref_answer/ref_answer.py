#!/usr/bin/env python3
"""
Reference answer for: FIFO vs SSTF Scheduling Answer Derivation: FIFO order: 7, 30, 8 -> Total time 795 (back-and-forth seeking) SSTF order: 7, 8, 30 -> Total time 375 (nearby blocks first) SSTF recognizes that after servicing block 7 on the outer track, block 8 is also on the outer track (no seek needed), while block 30 is on the inner track. By servicing 8 before 30, we avoid one long seek.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """With FIFO (-a 7,30,8):
- Block 7: Seek=0, Rotate=15, Transfer=30, Total=45
- Block 30: Seek=80, Rotate=220, Transfer=30, Total=330
- Block 8: Seek=80, Rotate=310, Transfer=30, Total=420
- Total time: 795 Optimal order: 7, 8, 30 (nearby blocks first) With SSTF (-p SSTF):
- Block 7: Seek=0, Rotate=15, Transfer=30, Total=45
- Block 8: Seek=0, Rotate=0, Transfer=30, Total=30 (sequential!)
- Block 30: Seek=80, Rotate=190, Transfer=30, Total=300
- Total time: 375 SSTF reduces time from 795 to 375 (over 50% improvement) by avoiding back-and-forth seeking."""


if __name__ == "__main__":
    print(get_reference_answer())
