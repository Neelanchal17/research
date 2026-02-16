#!/usr/bin/env python3
"""
Reference answer for: HDD Geometry Calculation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "40.96"

DERIVATION = '''
- Number of surfaces = 4 platters * 2 = 8 surfaces
- Total sectors = 8 * 20,000 * 500 = 80,000,000 sectors
- Total bytes = 80,000,000 * 512 = 40,960,000,000 bytes
- Capacity = 40,960,000,000 / 10^9 = 40.96 GB
'''

def get_reference_answer() -> str:
    return f"Answer: {EXPECTED_ANSWER}\n\nDerivation:\n{DERIVATION}"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)


if __name__ == "__main__":
    print(get_reference_answer())
