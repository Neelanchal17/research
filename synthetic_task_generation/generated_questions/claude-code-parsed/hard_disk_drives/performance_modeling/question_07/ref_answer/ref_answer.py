#!/usr/bin/env python3
"""
Reference answer for: Multi-Zone Disk Transfer Rate Model
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "49.2 MB/s"

DERIVATION = '''
Formulas from code:
- rotations_per_second = 7200 / 60 = 120 rps
- bytes_per_rotation = 800 sectors * 512 bytes = 409,600 bytes
- transfer_rate = 409,600 * 120 / 1,000,000 = 49.152 MB/s ≈ 49.2 MB/s
'''

def get_reference_answer() -> str:
    return f"Answer: {EXPECTED_ANSWER}\n\nDerivation:\n{DERIVATION}"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)


if __name__ == "__main__":
    print(get_reference_answer())
