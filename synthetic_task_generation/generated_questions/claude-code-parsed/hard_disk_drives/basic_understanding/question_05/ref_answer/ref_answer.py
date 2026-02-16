#!/usr/bin/env python3
"""
Reference answer for: CHS to LBA Addressing
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "101146"

DERIVATION = '''
- C = 100, H = 5, S = 32
- H_total = 16, S_per_track = 63
- LBA = (100 * 16 + 5) * 63 + (32 - 1)
- LBA = (1600 + 5) * 63 + 31
- LBA = 1605 * 63 + 31
- LBA = 101,115 + 31 = 101,146
'''

def get_reference_answer() -> str:
    return f"Answer: {EXPECTED_ANSWER}\n\nDerivation:\n{DERIVATION}"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)


if __name__ == "__main__":
    print(get_reference_answer())
