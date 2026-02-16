#!/usr/bin/env python3
"""
Reference answer for: HDD I/O Time Model
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "12.2 ms"

DERIVATION = '''
Formulas from code:
- rotational_latency = (60/rpm)/2 * 1000 = (60/7200)/2 * 1000 = 4.17 ms
- transfer_time = (4096/1024/1024) / 120 * 1000 = 0.033 ms
- avg_random_read = avg_seek + rotational_latency + transfer_time
- avg_random_read = 8 + 4.17 + 0.033 = 12.2 ms
'''

def get_reference_answer() -> str:
    return f"Answer: {EXPECTED_ANSWER}\n\nDerivation:\n{DERIVATION}"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)


if __name__ == "__main__":
    print(get_reference_answer())
