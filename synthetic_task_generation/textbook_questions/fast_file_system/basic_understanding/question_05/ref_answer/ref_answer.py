#!/usr/bin/env python3
"""
Reference answer for: FFS Dirspan Metric Analysis Answer Derivation: Dirspan measures the spread of files within a directory. Running with in.manyfiles -T -c shows dirspan for /, /j, and /t. FFS achieves low dirspan by keeping files near their parent directory.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """Dirspan measures the maximum distance between all inodes and data blocks within a directory. **Dirspan results for in.manyfiles:**
- Directory /: dirspan 28
- Directory /j: dirspan 20
- Directory /t: dirspan 34
- Average dirspan: 27.33 **Analysis:** 1. **Root (/) - dirspan 28:** Contains files /a-/i in group 0, clustered with the root inode. 2. **/j - dirspan 20:** Smallest dirspan. Directory and all its files (l, m, n, o, p, q, r, C) are in group 1, tightly packed together. 3. **/t - dirspan 34:** Largest dirspan but still reasonable. Contains 8 files with 3 blocks each, requiring more space in group 2. **How good is FFS at minimizing dirspan?** FFS does an excellent job because:
1. Files are placed in the same group as their parent directory
2. Data blocks are allocated near the file's inode
3. Related files cluster together naturally The dirspan values (20-34) are small compared to the potential maximum (300+ if files were
scattered across all groups). FFS's locality policy directly optimizes for low dirspan. **Benefit:** Low dirspan means directory operations like "ls -l" require minimal disk seeking."""


if __name__ == "__main__":
    print(get_reference_answer())
