#!/usr/bin/env python3
"""
Reference answer for: Same Additive Checksum, Different Data Answer Derivation: Additive checksum is commutative - any reordering gives same result. Example: -D 1,2,3,4 and -D 4,3,2,1 both give additive=10
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """Example pair with same additive checksum:
-D 1,2,3,4: Additive = 10
-D 4,3,2,1: Additive = 10 This occurs when:
1. The sum of bytes is the same (additive is commutative)
2. Any reordering of bytes produces same checksum
3. Sums differing by multiples of 256 also match This is a weakness: additive checksums cannot detect byte reordering."""


if __name__ == "__main__":
    print(get_reference_answer())
