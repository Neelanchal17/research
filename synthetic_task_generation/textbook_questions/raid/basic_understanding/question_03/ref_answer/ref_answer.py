#!/usr/bin/env python3
"""
Reference answer for: Reverse Mapping Mode in RAID Simulator Answer Derivation: In reverse mode, given physical operations, deduce the logical operation. Writes are identifiable by multiple disk updates or parity updates. The pattern of disks accessed reveals the RAID level and operation type.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """In reverse mode, given physical disk operations, you must deduce the logical operation: For RAID-0:
- Given disk D and offset O with chunk size C, logical block = (O / C) * (num_disks * C) + D * C + (O % C)
- Simplified for single-block chunks: logical block = O * num_disks + D For RAID-1:
- Physical reads from one disk of a mirrored pair indicate a logical read
- Physical writes to both disks of a pair indicate a logical write
- The offset on the disk equals the logical block / (num_disk_pairs) For RAID-4/5:
- Physical reads from data disks indicate logical reads
- Physical writes that include parity disk updates indicate logical writes
- Must account for parity disk position (fixed for RAID-4, rotating for RAID-5) Key observations:
1. Writes are identifiable by multiple disk updates (mirroring) or parity updates (RAID-4/5)
2. The pattern of disks accessed reveals the RAID level
3. For RAID-5, the parity disk position varies by stripe, helping identify stripe boundaries"""


if __name__ == "__main__":
    print(get_reference_answer())
