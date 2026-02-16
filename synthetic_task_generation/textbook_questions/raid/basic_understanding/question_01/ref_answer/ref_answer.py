#!/usr/bin/env python3
"""
Reference answer for: RAID Mapping Tests with Different RAID Levels Answer Derivation: RAID-0: Simple round-robin striping, Disk = A % N, Offset = A / N RAID-1: Mirrored pairs, each block on two consecutive disks RAID-4: Data striped on N-1 disks, parity always on last disk RAID-5: Parity rotates; LA skips parity disk, LS rotates data symmetrically
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """For RAID-0 (striping), logical block A maps to:
- Disk = A % number_of_disks
- Offset = A / number_of_disks For RAID-1 (mirroring), each block is written to two disks (mirrored pairs). Reads can go to either copy; writes must update both. For RAID-4, data is striped across N-1 disks with parity on the last disk:
- Data disk = A % (number_of_disks - 1)
- Offset = A / (number_of_disks - 1)
- Parity always on disk N-1 For RAID-5, parity rotates across disks:
- Left-Asymmetric (LA): Parity moves left by one disk per stripe; data blocks shift to skip the parity disk
- Left-Symmetric (LS): Parity moves left by one disk per stripe; data blocks rotate together in a more symmetric pattern The key difference is how data blocks are distributed when parity moves:
- LA: Data blocks 0,1,2 might be on disks 0,1,2 in stripe 0, but on disks 0,1,3 in stripe 1 (skipping parity)
- LS: Data blocks rotate more evenly, providing better load balancing for sequential access"""


if __name__ == "__main__":
    print(get_reference_answer())
