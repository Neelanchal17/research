#!/usr/bin/env python3
"""
Reference answer for: Effect of Rotation Rate on Disk Performance Answer Derivation: Rotation and transfer times scale inversely with rotation rate. With -R 0.1 (10x slower than default): - Rotation wait time: 10x longer - Transfer time: 10x longer (30 -> 300 time units) Seek time is independent of rotation rate, but the disk position when seeking completes depends on how much the disk rotated during the seek.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """Key observations: 1. Slower rotation rates dramatically increase both rotation wait and transfer time. 2. For -a 0: - -R 1: Total=195 - -R 0.5: Total=390 (2x slower) - -R 0.1: Total=1950 (10x slower) - -R 0.01: Total=19500 (100x slower) 3. General pattern: - Rotation and transfer times scale inversely with rotation rate - Seek time is independent of rotation rate - Disk rotates less during a seek with slower rotation, affecting post-seek rotation wait - Total time dominated by rotation and transfer at low rotation rates"""


if __name__ == "__main__":
    print(get_reference_answer())
