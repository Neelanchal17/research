#!/usr/bin/env python3
"""
Reference answer for: LFS Simulator: Hard Links This question explores hard link creation and reference counting in LFS.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """Running: ./lfs.py -L c,/foo:l,/foo,/bar:l,/foo,/goo -o -i **Blocks written for hard link creation:**
When creating a hard link:
1. New root directory data block (with new entry pointing to existing inode)
2. New root inode (updated pointer to new dir data)
3. New version of the target file's inode (refs incremented)
4. New imap chunk **Similarities to file creation:**
- Parent directory is updated with new entry
- Parent inode is updated
- Imap chunk is written
- Log-structured approach (all writes append) **Differences from file creation:**
- NO new inode number allocated (link points to existing inode)
- NO new file inode created (uses existing inode)
- Existing file's inode IS updated (ref count incremented)
- Directory entry points to existing inode number (not a new one) **Reference count changes:**
- After c,/foo: refs = 1 (one link from /foo)
- After l,/foo,/bar: refs = 2 (links from /foo and /bar)
- After l,/foo,/goo: refs = 3 (links from /foo, /bar, and /goo) The reference count ensures that the file's data remains accessible as long as at least one link exists. When a link is deleted, refs is decremented; only when refs reaches 0 is the inode freed."""


if __name__ == "__main__":
    print(get_reference_answer())
