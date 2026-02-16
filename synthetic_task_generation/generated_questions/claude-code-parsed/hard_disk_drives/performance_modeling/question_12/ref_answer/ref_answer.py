#!/usr/bin/env python3
"""
Reference answer for: Disk Power Model
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "5.04 W"

DERIVATION = '''
Formulas from code:
- active_time = 60 I/Os * 12 ms / 1000 = 0.72 seconds per minute
- idle_time = 60 - 0.72 = 59.28 seconds per minute
- avg_power = (0.72 * 8.0 + 59.28 * 5.0) / 60
- avg_power = (5.76 + 296.4) / 60 = 302.16 / 60 = 5.04 W
'''

def get_reference_answer() -> str:
    return f"Answer: {EXPECTED_ANSWER}\n\nDerivation:\n{DERIVATION}"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)


if __name__ == "__main__":
    print(get_reference_answer())
