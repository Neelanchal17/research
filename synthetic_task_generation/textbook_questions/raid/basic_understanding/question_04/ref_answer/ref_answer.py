#!/usr/bin/env python3
"""
Reference answer for: Request Size Effects on RAID I/O Patterns Answer Derivation: Larger requests span more disks and can enable full-stripe writes. RAID-4/5 are most efficient when writes align with stripe boundaries. Full-stripe writes avoid the read-modify-write parity overhead.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """As request size increases: 1. More physical I/Os are generated per logical request as the data spans more disks
2. For RAID-0: I/Os scale linearly with request size across disks, good parallelism
3. For RAID-1: Each logical write becomes 2x physical writes regardless of size
4. For RAID-4/5: The efficiency depends on whether requests align with stripe boundaries RAID-4 and RAID-5 are most I/O efficient when:
- Request size equals or exceeds the stripe size (full-stripe writes)
- With 4 disks and 4KB chunks, stripe size = 3 * 4KB = 12KB (for data portion)
- A 12KB or larger aligned write can do a full-stripe write: compute parity from new data, write all blocks in parallel
- No read-modify-write overhead needed for full-stripe writes For sequential workloads:
- Full-stripe writes are naturally achieved
- RAID-4/5 perform at (N-1) * S for both reads and writes
- Efficiency dramatically improves compared to random small writes Key insight: For RAID-4/5, write request sizes that are multiples of (num_data_disks * chunk_size) enable full-stripe writes and eliminate the parity read-modify-write penalty."""


if __name__ == "__main__":
    print(get_reference_answer())
