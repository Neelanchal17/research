#!/usr/bin/env python3
"""
Reference answer for: Zone Bit Recording Answer Derivation: With -z 10,20,30: - Outer: 36 blocks, 10 degrees each, transfer=10 time units - Middle: 18 blocks, 20 degrees each, transfer=20 time units - Inner: 12 blocks, 30 degrees each, transfer=30 time units Bandwidth = 1 / transfer_time per sector Outer has 3x bandwidth of inner track.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """With -z 10,20,30:
- Outer track: 36 blocks (360/10), 10 degrees each
- Middle track: 18 blocks (360/20), 20 degrees each
- Inner track: 12 blocks (360/30), 30 degrees each Transfer time:
- Outer: 10 time units/block
- Middle: 20 time units/block
- Inner: 30 time units/block Bandwidth (sectors per unit time):
- Outer: 0.1 sectors/time
- Middle: 0.05 sectors/time
- Inner: 0.033 sectors/time Outer track has 3x bandwidth of inner track. Implications:
- Frequently accessed data should go on outer tracks
- Zone affects scheduling algorithm performance estimates
- Total capacity increases with ZBR"""


if __name__ == "__main__":
    print(get_reference_answer())
