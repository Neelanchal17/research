#!/usr/bin/env python3
"""
Reference answer for: Varying Seed for Checksums Answer Derivation: Practice computing checksums with different seeds. For each seed, the simulator generates different random data.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """With -s 1: Data 98, 7, 207, 102
- Additive: 158, XOR: 16, Fletcher: (159, 189) With -s 2: Data 129, 80, 238, 45
- Additive: 236, XOR: 168, Fletcher: (237, 207) With -s 3: Data 88, 87, 155, 249
- Additive: 67, XOR: 177, Fletcher: (69, 68) The exercise reinforces how to compute each checksum type systematically."""


if __name__ == "__main__":
    print(get_reference_answer())
