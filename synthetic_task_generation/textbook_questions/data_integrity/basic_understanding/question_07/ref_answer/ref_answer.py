#!/usr/bin/env python3
"""
Reference answer for: Comparing Checksums for Reordered Data Answer Derivation: -D 1,2,3,4: Additive=10, XOR=4, Fletcher=(10,20) -D 4,3,2,1: Additive=10, XOR=4, Fletcher=(10,30) Fletcher's 'b' component changes, detecting the reorder.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """For -D 1,2,3,4:
- Additive: 10, XOR: 4, Fletcher: (10, 20) For -D 4,3,2,1:
- Additive: 10 (same), XOR: 4 (same), Fletcher: (10, 30) (different!) Fletcher is better because:
1. Detects reordering that additive/XOR miss
2. The 'b' component accumulates position-weighted info
3. Earlier bytes contribute more to 'b' through subsequent additions
4. Catches transposition and block-swap errors"""


if __name__ == "__main__":
    print(get_reference_answer())
