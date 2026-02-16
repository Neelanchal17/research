#!/usr/bin/env python3
"""
Reference answer for: HDD IOPS and Throughput Model
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "75 IOPS"

DERIVATION = '''
Formulas from code:
- rotational_latency = (60/7200)/2 * 1000 = 4.17 ms
- transfer_time = (4096/1024/1024) / 150 * 1000 = 0.027 ms
- io_time = 9 + 4.17 + 0.027 = 13.2 ms
- random_iops = 1000 / 13.2 = 75.8 IOPS ≈ 75 IOPS
'''

def get_reference_answer() -> str:
    return f"Answer: {EXPECTED_ANSWER}\n\nDerivation:\n{DERIVATION}"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)


if __name__ == "__main__":
    print(get_reference_answer())
