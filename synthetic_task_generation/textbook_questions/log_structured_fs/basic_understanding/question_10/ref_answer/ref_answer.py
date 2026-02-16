#!/usr/bin/env python3
"""
Reference answer for: LFS Simulator: Inode Allocation Policies This question compares sequential vs random inode allocation policies.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """**Sequential allocation (-a s):**
- Inode numbers assigned as 1, 2, 3, 4, 5, ... sequentially
- All inodes fall within the first imap chunk
- Only ONE imap chunk needs updating repeatedly
- Checkpoint region only points to one imap chunk **Random allocation (-a r):**
- Inode numbers are scattered (e.g., 47, 203, 12, 156, ...)
- Inodes spread across MULTIPLE imap chunks
- Multiple imap chunks need to be written
- Checkpoint region points to multiple imap chunk locations **On-disk differences:** 1. **Imap chunks**: Sequential uses fewer imap chunks (clustering). Random spreads across many chunks.
2. **Checkpoint region**: Sequential has fewer non-null entries. Random has more entries.
3. **Disk space**: Random uses more space for imap metadata.
4. **Locality**: Sequential keeps metadata together. Random scatters it. **Implications for real LFS:** 1. **Read performance**: Sequential improves cache efficiency for imap access.
2. **Write efficiency**: Sequential writes to same imap chunk repeatedly.
3. **Recovery**: Fewer imap chunks to scan with sequential allocation.
4. **Real-world**: The imap is typically cached in memory, but sequential still provides better locality for cold starts and reduces fragmentation."""


if __name__ == "__main__":
    print(get_reference_answer())
