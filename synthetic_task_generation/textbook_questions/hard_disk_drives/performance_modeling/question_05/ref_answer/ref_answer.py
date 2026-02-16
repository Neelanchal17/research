#!/usr/bin/env python3
"""
Reference answer for: SATF vs SSTF Scheduling Answer Derivation: SSTF minimizes seek time only. SATF minimizes total access time (seek + rotation + transfer). For -a 7,30,8: Both give same order because block 8 is on same track as 7. SATF outperforms SSTF when: - Requests are on nearby tracks (similar seek times) - Rotational positions differ significantly - Time saved on rotation > extra seek time
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """For -a 7,30,8: No difference. Both SATF and SSTF choose order 7, 8, 30.
Block 8 is on same track as block 7, so no seek/rotation trade-off. SATF outperforms SSTF when:
1. Requests are on nearby tracks (similar seek times)
2. Rotational positions differ significantly
3. Time saved on rotation exceeds extra seek time Example: Requests on adjacent tracks where the farther block is
better positioned rotationally. General rule:
- Fast seeks favor SATF (rotation becomes bottleneck)
- Slow seeks favor SSTF (seek dominates)
- SATF particularly helps with nearby tracks and varied rotational positions"""


if __name__ == "__main__":
    print(get_reference_answer())
