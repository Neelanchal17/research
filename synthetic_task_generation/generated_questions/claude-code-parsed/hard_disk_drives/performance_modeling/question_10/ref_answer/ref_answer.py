#!/usr/bin/env python3
"""
Reference answer for: Workload Characterization Model
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "12.20 ms"

DERIVATION = '''
Formulas from code (random 4KB, is_sequential=0):
- rotational_latency = (60/7200) / 2 * 1000 = 4.17 ms
- transfer_time = (4/1024) / 120 * 1000 = 0.033 ms
- io_latency = 8.0 + 4.17 + 0.033 = 12.20 ms
'''

def get_reference_answer() -> str:
    return f"Answer: {EXPECTED_ANSWER}\n\nDerivation:\n{DERIVATION}"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)


if __name__ == "__main__":
    print(get_reference_answer())
