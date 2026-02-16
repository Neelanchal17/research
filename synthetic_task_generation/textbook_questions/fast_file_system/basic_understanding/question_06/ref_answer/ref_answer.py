#!/usr/bin/env python3
"""
Reference answer for: FFS Inode Table Size Impact on Layout Answer Derivation: With -i 5, each group can only hold 5 inodes. Files overflow to other groups when parent's group is full. This significantly increases dirspan as files scatter across groups.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """With -i 5, the inode table per group shrinks from 10 to 5 inodes, causing significant layout changes. **Layout changes:**
- Files overflow from their parent's group when all 5 inode slots are used
- Files from the same directory end up scattered across multiple groups
- The careful locality FFS normally achieves is disrupted **Example layout with -i 5:**
- Group 0: /, /a, /b, /c, /d (5 inodes - full)
- Group 1: /e, /f, /g, /h, /i (overflow from group 0)
- Groups 2-5: /j, /t and their files spread across multiple groups **Dirspan impact:** Default (-i 10):
- /: 28, /j: 20, /t: 34
- Average: 27.33 With -i 5:
- /: 49, /t: 78, /j: 116
- Average: 81.00 **The dirspan nearly triples (27 to 81)!** **Key insights:**
1. Smaller inode tables force file scattering across groups
2. Directory locality is broken when inodes overflow
3. Adequate inode table size is essential for FFS locality optimization
4. This demonstrates the importance of proper file system configuration"""


if __name__ == "__main__":
    print(get_reference_answer())
