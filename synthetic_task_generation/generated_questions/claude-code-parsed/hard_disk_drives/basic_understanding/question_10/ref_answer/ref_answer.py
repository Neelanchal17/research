#!/usr/bin/env python3
"""
Reference answer for: Disk Component Identification
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "9,4.17,8.33,150"

DERIVATION = '''
1. Average seek time: ~9 ms (typical for desktop HDDs)
2. Average rotational latency: 60/7200/2 * 1000 = 4.17 ms (half rotation)
3. Full rotation time: 60/7200 * 1000 = 8.33 ms
4. Maximum transfer rate: ~150 MB/s (modern HDDs)
'''

def get_reference_answer() -> str:
    return f"Answer: {EXPECTED_ANSWER}\n\nDerivation:\n{DERIVATION}"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)


if __name__ == "__main__":
    print(get_reference_answer())
