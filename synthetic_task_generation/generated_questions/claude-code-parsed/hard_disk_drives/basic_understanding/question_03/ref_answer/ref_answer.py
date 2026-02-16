#!/usr/bin/env python3
"""
Reference answer for: Rotational Latency Calculation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "6.0,3.0"

DERIVATION = '''
- Full rotation time = 60 seconds / 10,000 rotations = 0.006 s = 6 ms
- Average rotational latency = Full rotation / 2 = 6 / 2 = 3 ms
'''

def get_reference_answer() -> str:
    return f"Answer: {EXPECTED_ANSWER}\n\nDerivation:\n{DERIVATION}"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)


if __name__ == "__main__":
    print(get_reference_answer())
