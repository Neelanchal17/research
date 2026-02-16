#!/usr/bin/env python3
"""
Reference answer for: Computing Basic Checksums Answer Derivation: Using checksum.py with default settings (seed=0): Data values: 216, 194, 107, 214 Additive: (216 + 194 + 107 + 214) mod 256 = 219 XOR: 216 ^ 194 ^ 107 ^ 214 = 167 Fletcher: a=221, b=89
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """Running checksum.py with default settings (seed=0) generates:
Data values: 216, 194, 107, 214 Additive checksum: (216 + 194 + 107 + 214) mod 256 = 731 mod 256 = 219 XOR checksum: 216 XOR 194 XOR 107 XOR 214 = 167 Fletcher checksum:
- Start: a=0, b=0
- After 216: a=216, b=216
- After 194: a=155, b=116
- After 107: a=7, b=123
- After 214: a=221, b=89
- Result: (221, 89)"""


if __name__ == "__main__":
    print(get_reference_answer())
