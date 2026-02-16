#!/usr/bin/env python3
"""
Reference answer for: Different Additive and XOR Checksum Answer Derivation: Most data with multiple non-zero bytes will have different checksums. Example: -D 1,2,3,4 gives additive=10, XOR=4
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """Example: -D 1,2,3,4
- Additive: (1+2+3+4) mod 256 = 10
- XOR: 1^2^3^4 = 4
These are different (10 vs 4). This occurs with most data containing multiple non-zero bytes because:
1. XOR is bitwise with no carry; addition has carry propagation
2. Even pairs of identical bytes XOR to 0 but add to 2x the value
3. Most random data will have different additive and XOR results"""


if __name__ == "__main__":
    print(get_reference_answer())
