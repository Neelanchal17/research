#!/usr/bin/env python3
"""
Reference answer for: RAID Sequential Workload Performance Answer Derivation: Sequential I/O enables full-stripe writes in RAID-4/5. RAID-4 and RAID-5 perform identically for sequential at (N-1)*S. Optimal write size should align with stripe size for efficiency.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """Sequential workload performance analysis: Sequential Reads:
- RAID-0: N * S (all disks contribute)
- RAID-1: (N/2) * S (reads from one of each mirrored pair)
- RAID-4: (N-1) * S (parity disk not used for reads)
- RAID-5: (N-1) * S (same as RAID-4, parity blocks skipped during reads) Sequential Writes:
- RAID-0: N * S (all disks contribute)
- RAID-1: (N/2) * S (writes to both disks in pair, but in parallel)
- RAID-4: (N-1) * S (full-stripe writes, parity computed from new data)
- RAID-5: (N-1) * S (same as RAID-4 for sequential) Effect of request size:
- Larger request sizes improve efficiency by amortizing overhead
- For RAID-4/5, request sizes that are multiples of stripe size are optimal
- With 4 disks and 4KB chunks: stripe data size = 3 * 4KB = 12KB
- Writing in 12KB (or larger multiples) allows full-stripe writes Optimal write size for RAID-4/5:
- Write size should be >= (num_data_disks * chunk_size)
- For 4 disks with 4KB chunks: write 12KB or more at a time
- This enables full-stripe writes and avoids read-modify-write overhead
- Larger writes (24KB, 36KB, etc.) are also efficient as they span complete stripes Key insight: For sequential workloads, RAID-4 and RAID-5 perform identically at (N-1)*S, making RAID-5's rotating parity primarily beneficial for random write workloads."""


if __name__ == "__main__":
    print(get_reference_answer())
