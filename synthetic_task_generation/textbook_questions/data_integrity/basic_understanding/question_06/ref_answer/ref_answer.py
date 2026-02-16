#!/usr/bin/env python3
"""
Reference answer for: Same XOR Checksum, Different Data Answer Derivation: XOR is commutative, and x^x=0. Example: -D 1,2,3,4 and -D 4,3,2,1 both give XOR=4 Example: -D 0,0,0,5 and -D 1,1,0,5 both give XOR=5
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """Example pairs with same XOR checksum:
-D 1,2,3,4: XOR = 4
-D 4,3,2,1: XOR = 4 Or:
-D 0,0,0,5: XOR = 5
-D 1,1,0,5: XOR = 5 (1^1=0) This occurs when:
1. Bytes are reordered (XOR is commutative)
2. Pairs of identical bytes are added/removed (x^x=0) Weakness: Cannot detect reordering or pair insertions."""


if __name__ == "__main__":
    print(get_reference_answer())
