#!/usr/bin/env python3
"""
Reference answer for: Rotational Latency Optimization
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "3.6 ms"

DERIVATION = '''
Formulas from code:
- rotation_time = (60/10000) * 1000 = 6 ms per rotation
- time_per_sector = 6 / 100 = 0.06 ms per sector
- distance = 80 - 20 = 60 sectors (target ahead)
- rotational_latency = 60 * 0.06 = 3.6 ms
'''

def get_reference_answer() -> str:
    return f"Answer: {EXPECTED_ANSWER}\n\nDerivation:\n{DERIVATION}"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)


if __name__ == "__main__":
    print(get_reference_answer())
