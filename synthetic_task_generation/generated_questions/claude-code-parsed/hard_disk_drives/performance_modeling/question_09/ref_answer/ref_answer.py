#!/usr/bin/env python3
"""
Reference answer for: HDD I/O Simulator Model
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "13.21 ms"

DERIVATION = '''
Formulas from code:
- avg_rotational_latency = (60/7200) * 1000 / 2 = 4.17 ms
- transfer_time = (4/1024) / 100 * 1000 = 0.039 ms
- random_io_latency = 9.0 + 4.17 + 0.039 = 13.21 ms
'''

def get_reference_answer() -> str:
    return f"Answer: {EXPECTED_ANSWER}\n\nDerivation:\n{DERIVATION}"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)


if __name__ == "__main__":
    print(get_reference_answer())
