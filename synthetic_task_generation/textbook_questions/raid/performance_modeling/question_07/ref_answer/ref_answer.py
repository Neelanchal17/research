#!/usr/bin/env python3
"""
Reference answer for: RAID Random Write Performance Scaling Answer Derivation: RAID-0: N * R, best performance RAID-1: (N/2) * R, mirroring overhead RAID-4: R/2, parity bottleneck, does not scale RAID-5: (N/4) * R, distributed parity, scales with disks
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """For 100 random writes, the scaling behavior changes dramatically: RAID-0:
- Performance scales linearly: N * R
- 4 disks: 100 writes distributed across 4 disks = 25 writes each
- Time estimate: 25 * 10ms = 250ms RAID-1:
- Each write goes to 2 disks (mirrored)
- Effective throughput: (N/2) * R
- 4 disks (2 pairs): Each disk sees 50 writes
- Time estimate: 50 * 10ms = 500ms (2x slower than RAID-0) RAID-4 (the "small write problem"):
- Parity disk is a bottleneck: ALL writes must update parity disk
- Each logical write = 2 reads + 2 writes = 4 I/Os
- Parity disk sees 100 writes (and 100 reads)
- Time estimate: 200 * 10ms = 2000ms (8x slower than RAID-0)
- Performance does NOT scale with more disks RAID-5:
- Parity distributed, so parallelism is possible
- Each logical write = 4 physical I/Os (2 reads + 2 writes)
- These 4 I/Os are distributed across all disks
- Effective throughput: (N/4) * R
- 4 disks: 400 total I/Os / 4 disks = 100 I/Os per disk
- Time estimate: 100 * 10ms = 1000ms (4x slower than RAID-0)
- Scales with more disks (unlike RAID-4) Key insight: RAID-4's parity disk bottleneck prevents scaling for writes. RAID-5's rotating parity distributes the load and scales better."""


if __name__ == "__main__":
    print(get_reference_answer())
