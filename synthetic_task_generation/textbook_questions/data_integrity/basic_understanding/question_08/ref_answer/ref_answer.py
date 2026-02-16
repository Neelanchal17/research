#!/usr/bin/env python3
"""
Reference answer for: Fletcher Checksum Collision Answer Derivation: -D 0,1,2,3 gives Fletcher=(6,10) -D 255,1,2,3 also gives Fletcher=(6,10) because 255 mod 255 = 0 Collisions occur due to mod 255 arithmetic.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """-D 0,1,2,3: Fletcher = (6, 10)
-D 255,1,2,3: Fletcher = (6, 10) - COLLISION! This works because 255 mod 255 = 0. Fletcher collisions occur when:
1. Changes sum to 0 mod 255 in 'a' with compensating 'b' effects
2. Values differ by 255 (mod 255 arithmetic)
3. With 65025 possible values (255*255), collisions guaranteed for larger data
4. Random collision probability is ~1/65025"""


if __name__ == "__main__":
    print(get_reference_answer())
