#!/usr/bin/env python3
"""
Reference answer for: Effect of Seek Rate on Disk Performance Answer Derivation: Seek time = (TrackDistance * TrackWidth) / SeekSpeed With TrackWidth = 40: - -S 1: 40 time units per track - -S 2: 20 time units per track - -S 4: 10 time units per track - etc. Only requests requiring seeks (-a 30, -a 7,30,8, -a 10,11,12,13) are affected. Rotation and transfer times remain unchanged.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """Key observations: 1. For requests that don't require seeking (-a 0, -a 6), seek rate has no effect. 2. For -a 30 (requires 2 track seeks): - -S 1: Seek=80, Total=300 - -S 2: Seek=40, Total=260 - -S 4: Seek=20, Total=240 - -S 8: Seek=10, Total=230 - -S 10: Seek=8, Total=228 - -S 40: Seek=2, Total=222 - -S 0.1: Seek=800, Total=1020 3. For -a 7,30,8: Multiple seeks benefit more from higher seek rates. 4. General pattern: - Seek time scales inversely with seek rate - Rotation and transfer times unaffected - Random workloads benefit most from faster seeks - Sequential access sees no benefit"""


if __name__ == "__main__":
    print(get_reference_answer())
