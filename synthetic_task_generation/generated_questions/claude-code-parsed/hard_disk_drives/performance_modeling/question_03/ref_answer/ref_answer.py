#!/usr/bin/env python3
"""
Reference answer for: Disk Queue Depth Performance Model
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "20 ms"

DERIVATION = '''
Formulas from code (M/M/1 queue):
- service_rate (mu) = 1000 / 10 = 100 requests/sec
- utilization (rho) = 50 / 100 = 0.5
- avg_response_time = 1 / (mu - lambda) = 1 / (100 - 50) = 1/50 sec = 20 ms
'''

def get_reference_answer() -> str:
    return f"Answer: {EXPECTED_ANSWER}\n\nDerivation:\n{DERIVATION}"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)


if __name__ == "__main__":
    print(get_reference_answer())
