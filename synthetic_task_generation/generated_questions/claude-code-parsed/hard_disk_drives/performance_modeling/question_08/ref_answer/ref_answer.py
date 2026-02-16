#!/usr/bin/env python3
"""
Reference answer for: Track Skew Calculation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "30 sectors"

DERIVATION = '''
Formulas from code:
- rotation_time = (60/7200) * 1000 = 8.33 ms
- time_per_sector = 8.33 ms / 500 = 0.01667 ms = 16.67 us
- sectors_during_seek = 0.5 ms / 0.01667 ms = 500 us / 16.67 us = 30 sectors
- optimal_skew = 30 sectors
'''

def get_reference_answer() -> str:
    return f"Answer: {EXPECTED_ANSWER}\n\nDerivation:\n{DERIVATION}"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)


if __name__ == "__main__":
    print(get_reference_answer())
