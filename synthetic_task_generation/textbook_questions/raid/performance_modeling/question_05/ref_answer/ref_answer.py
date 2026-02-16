#!/usr/bin/env python3
"""
Reference answer for: RAID Performance Estimation for Random Reads Answer Derivation: Random read performance depends on how many disks can service reads. RAID-0/1/5 use all 4 disks for reads. RAID-4 only uses 3 data disks (parity disk idle for reads).
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """For 100 random reads with 4 disks: RAID-0:
- All 4 disks can service reads
- Each disk handles approximately 25 reads
- Total time approximately: 25 * (seek_time + transfer_time)
- Best random read performance RAID-1:
- All 4 disks can service reads (reads can go to either mirror copy)
- Load balanced across all disks
- Each disk handles approximately 25 reads
- Performance similar to RAID-0 for reads RAID-4:
- Only 3 data disks service reads (parity disk not used for normal reads)
- Each data disk handles approximately 33 reads
- Total time approximately: 33 * (seek_time + transfer_time)
- Slightly worse than RAID-0/1 RAID-5:
- All 4 disks can service reads (parity distributed)
- Each disk handles approximately 25 reads
- Performance similar to RAID-0 for reads With default simulator parameters (seek_time=10ms, transfer_time=0.1ms per block):
- RAID-0/1/5: ~250ms total (25 random I/Os per disk * 10ms each)
- RAID-4: ~330ms total (33 random I/Os per data disk * 10ms each) Key insight: Random read performance scales with the number of disks that can service reads independently."""


if __name__ == "__main__":
    print(get_reference_answer())
