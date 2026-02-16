#!/usr/bin/env python3
"""
Reference answer for: Same Additive and XOR Checksum Answer Derivation: Find data where (a+b+c+d) mod 256 equals a^b^c^d. Simplest case: only one non-zero byte, e.g., -D 4,0,0,0 Both additive and XOR will equal 4.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """Example: -D 4,0,0,0 (or any single non-zero byte with zeroes)
- Additive: 4 mod 256 = 4
- XOR: 4 ^ 0 ^ 0 ^ 0 = 4 This occurs when:
1. There is only one non-zero byte (sum = XOR for single value)
2. The sum of bytes equals the XOR result (rare for multiple non-zero bytes) Other examples: -D 5,0,0,0, -D 0,255,0,0, -D 0,0,0,128"""


if __name__ == "__main__":
    print(get_reference_answer())
