#!/usr/bin/env python3
"""
Reference answer for: FFS File Fragmentation Analysis Answer Derivation: in.fragmented creates a checkerboard pattern by creating files, deleting alternates, then creating a larger file. File /i ends up fragmented in the gaps between remaining files.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """The in.fragmented scenario creates a fragmented layout: **What happens:**
1. Files /a-/h created (1 block each) in positions 1-8
2. Alternate files deleted (/a, /c, /e, /g), creating gaps
3. File /i (8 blocks) fills the gaps first, then continues contiguously **File /i's data layout:**
Blocks are at positions: 1, 3, 5, 7 (gaps), then 9, 10, 11, 12 (contiguous)
Pattern in data area: `ibidifihi iii` **What's interesting:**
File /i's blocks are interleaved with files /b, /d, /f, /h in a "checkerboard" pattern.
The first 4 blocks use the gaps from deleted files. **Why this is problematic:** 1. **Sequential read degradation:** Reading /i requires back-and-forth seeking even though all blocks are in group 0. 2. **Increased latency:** What should be 8 sequential block reads becomes scattered reads. 3. **Lost locality:** The whole point of cylinder groups is locality, but fragmentation within a group destroys this benefit. 4. **Larger filespan:** /i has filespan of 21 instead of a smaller contiguous span. 5. **Real-world impact:** This models what happens on filesystems over time as files are created and deleted. This demonstrates that FFS's group-level organization doesn't prevent intra-group fragmentation."""


if __name__ == "__main__":
    print(get_reference_answer())
