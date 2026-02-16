#!/usr/bin/env python3
"""
Reference answer for: FFS Directory Placement Policy with -A Flag Answer Derivation: With -A 2, directories are placed based on pairs of groups with most free inodes. This results in better locality compared to default policy when inode tables are small. Dirspan improves significantly from 81 to 48.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """With -A 2, FFS looks at groups in pairs when placing new directories. **How -A 2 changes allocation:**
- Default (-A 1): Pick the single group with most free inodes
- With -A 2: Pick the pair of consecutive groups with most combined free inodes **Dirspan comparison with -i 5:** Without -A 2 (default):
- Average dirspan: 81.00
- Files scattered to distant groups as inodes run out With -A 2:
- Average dirspan: 48.33
- Files overflow to adjacent groups (better locality) **Why this policy is good:** 1. **Better locality:** When a directory's group fills, overflow goes to the neighboring group rather than a distant one. 2. **Lower dirspan:** Consecutive groups have smaller address differences, so even when files span multiple groups, the total spread is smaller. 3. **40% reduction in dirspan:** From 81 to 48 average dirspan. 4. **Balanced approach:** Still spreads directories across the disk to avoid bottlenecks, but keeps related content in nearby groups. 5. **Predictable overflow:** System administrators can better predict where files will end up when groups fill. This demonstrates that allocation policies matter significantly for file system performance."""


if __name__ == "__main__":
    print(get_reference_answer())
