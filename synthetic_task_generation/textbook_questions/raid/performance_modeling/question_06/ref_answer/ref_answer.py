#!/usr/bin/env python3
"""
Reference answer for: RAID Performance Scaling with Number of Disks Answer Derivation: RAID-0/1/5 scale linearly with N disks for reads. RAID-4 scales with N-1 disks (parity disk overhead). All levels show good scaling behavior for read workloads.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """As the number of disks increases from 4 to 8 to 16: RAID-0:
- Performance scales linearly with disk count
- 4 disks: 4R, 8 disks: 8R, 16 disks: 16R
- Perfect scaling for random reads RAID-1:
- Performance scales linearly with disk count
- 4 disks: 4R, 8 disks: 8R, 16 disks: 16R
- All disks can serve reads independently RAID-4:
- Performance scales linearly but with N-1 disks
- 4 disks: 3R, 8 disks: 7R, 16 disks: 15R
- Parity disk is always excluded from reads
- The percentage overhead of the parity disk decreases as N grows: (N-1)/N approaches 1 RAID-5:
- Performance scales linearly with disk count
- 4 disks: 4R, 8 disks: 8R, 16 disks: 16R
- Distributed parity allows all disks to serve reads For timing with 100 random reads:
- More disks = less time per disk = faster completion
- 4 disks: ~25 I/Os per disk, 8 disks: ~12.5 I/Os per disk
- Total time decreases roughly linearly as disks increase Key insight: All RAID levels scale approximately linearly for reads, but RAID-4 has a constant overhead of one disk dedicated to parity."""


if __name__ == "__main__":
    print(get_reference_answer())
