#!/usr/bin/env python3
"""
Reference answer for: HDD I/O Time Calculation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "13.21"

DERIVATION = '''
- Seek time: 9 ms (given)
- Rotational latency: (60/7200)/2 = 0.00417 s = 4.17 ms
- Transfer time: 4 KB / 100 MB/s = 4/102400 s = 0.039 ms
- Total: 9 + 4.17 + 0.04 = 13.21 ms
'''

def get_reference_answer() -> str:
    return f"Answer: {EXPECTED_ANSWER}\n\nDerivation:\n{DERIVATION}"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)


if __name__ == "__main__":
    print(get_reference_answer())
