#!/usr/bin/env python3
"""
Reference answer for: Garbage Collection Watermarks Answer Derivation:
- High watermark (-G) triggers GC start when N blocks are in use
- Low watermark (-g) triggers GC stop when M blocks are in use
- Must have -g < -G for GC to have work to do
- Must have -G < num_blocks to trigger before device is full
- Reasonable values: -G 8 -g 6 for 12 block system
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """For a working system with 12 blocks, watermarks should be set so that:
1. High watermark (-G) triggers GC before all blocks are consumed
2. Low watermark (-g) is less than high watermark
3. There's enough headroom for GC to copy live pages Reasonable values: `-G 8 -g 6` or `-G 6 -g 4` Running `python ssd.py -T log -n 1000 -G 8 -g 6 -C -F` shows:
- Normal writes proceed until 8 blocks are in use
- GC triggers, reading live pages and copying them to current location
- Blocks with dead pages are erased and freed
- GC continues until only 6 blocks are in use
- Normal operation resumes Key considerations:
- If -G is too high (>= num_blocks), GC never runs, device fills up
- If -G is too low, GC runs too frequently, hurting performance
- Gap between -G and -g determines how much GC does per cycle
- Low watermark must be achievable (enough dead pages must exist) With proper watermarks, the system can run indefinitely, recycling blocks as needed while maintaining write performance."""


if __name__ == "__main__":
    print(get_reference_answer())
