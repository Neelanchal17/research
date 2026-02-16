#!/usr/bin/env python3
"""
Reference answer for: Seek Time Model
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "7.24 ms"

DERIVATION = '''
From code (distance=500 >= threshold=100, so large seek):
- seek_time = large_seek_base_ms + sqrt(distance / large_seek_divisor)
- seek_time = 5.0 + sqrt(500 / 100)
- seek_time = 5.0 + sqrt(5)
- seek_time = 5.0 + 2.236 = 7.24 ms
'''

def get_reference_answer() -> str:
    return f"Answer: {EXPECTED_ANSWER}\n\nDerivation:\n{DERIVATION}"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)


if __name__ == "__main__":
    print(get_reference_answer())
