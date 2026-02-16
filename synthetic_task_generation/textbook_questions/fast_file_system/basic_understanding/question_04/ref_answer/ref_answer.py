#!/usr/bin/env python3
"""
Reference answer for: FFS Manyfiles Allocation Policy Answer Derivation: FFS places regular files in the same group as their parent directory. Directories are placed in groups with the most free inodes to spread load. This results in clustering files by directory while spreading directories.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """FFS allocation policies for in.manyfiles: **Policy 1: Regular files go in parent's group**
- Files /a-/i (in root /) are placed in group 0 with their parent
- Files in /j go in the same group as /j
- Files in /t go in the same group as /t **Policy 2: New directories go in group with most free inodes**
- Directory /j is placed in a group with many free inodes (not group 0)
- Directory /t is placed in another group with many free inodes **Expected layout:**
- Group 0: / (root), /a, /b, /c, /d, /e, /f, /g, /h, /i
- Different group: /j directory + all its files (l, m, n, o, p, q, r, C)
- Another group: /t directory + all its files (u, v, w, x, y, z, A, B) **Key insights:**
1. Files are clustered with their parent directory (good for directory traversal)
2. Directories are spread across groups (prevents any group from filling up)
3. This maintains locality within directories while balancing overall disk usage
4. Reading all files in a directory requires minimal seeking since they're in the same group"""


if __name__ == "__main__":
    print(get_reference_answer())
