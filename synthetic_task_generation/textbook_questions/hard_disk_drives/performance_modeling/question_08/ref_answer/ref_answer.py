#!/usr/bin/env python3
"""
Reference answer for: Scheduling Window Size Answer Derivation: Window=1: All policies equivalent (only one request visible) Larger windows: More optimization possible, but diminishing returns Practical window sizes: 8-32 requests capture most benefit
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """Window size effects on SATF performance: Window=1:
- All policies (FIFO, SSTF, SATF) produce identical results
- Only one request visible, no reordering possible
- Proves scheduler power comes from lookahead As window increases:
- Performance improves (lower total time)
- More reordering opportunities
- Diminishing returns after window size 8-16 Typical findings with 1000 random requests:
- Window=1: Same as FIFO
- Window=2-4: Noticeable improvement
- Window=8-16: Most benefit captured
- Window=100+: Minimal additional improvement Practical implications:
- Real disks use moderate windows (32-128)
- NCQ typically supports 32 commands
- Too large wastes computation without proportional benefit"""


if __name__ == "__main__":
    print(get_reference_answer())
