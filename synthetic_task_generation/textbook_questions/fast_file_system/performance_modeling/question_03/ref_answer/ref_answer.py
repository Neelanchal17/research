#!/usr/bin/env python3
"""
Reference answer for: FFS Filespan Metric Analysis Answer Derivation: Filespan measures the maximum distance between blocks of a file. With -L 4, the file spans all 10 groups, giving a large filespan. With -L 100, the file fits in 1-2 groups, giving a small filespan. Higher -L values result in smaller filespan (more concentrated files).
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """Filespan measures the maximum distance between any two blocks of a file (including inode). **With -L 4:**
- File /a is spread across all 10 groups (4 blocks per group)
- Inode in group 0, data blocks span groups 0-9
- Filespan is large (approximately 360-370 block addresses)
- The file spans nearly the entire simulated disk **With -L 100:**
- File /a (40 blocks) fits entirely in group 0 (since 40 < 100)
- All blocks are in the same group
- Filespan is small (approximately 39-49 block addresses)
- The file is concentrated in one group **Relationship between -L and filespan:**
- Low -L values (like 4): Large filespan because files are spread across many groups
- High -L values (like 100): Small filespan because files stay concentrated The filespan with -L 4 is roughly 10x larger than with -L 100, corresponding to the
file being spread across 10 groups vs 1 group. **Implications:**
- Smaller filespan = less seeking needed to read the file = better sequential read performance
- Larger filespan = file spread out = worse for individual file but may preserve locality for other files"""


if __name__ == "__main__":
    print(get_reference_answer())
