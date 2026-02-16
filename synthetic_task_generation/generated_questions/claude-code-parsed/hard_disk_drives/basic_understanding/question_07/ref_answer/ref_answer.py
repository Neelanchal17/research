#!/usr/bin/env python3
"""
Reference answer for: SSTF Seek Time Calculation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "10500"

DERIVATION = '''
Starting at track 2500, SSTF selects closest track each time:
1. 2500 -> 2700: distance = 200
2. 2700 -> 3000: distance = 300
3. 3000 -> 1500: distance = 1500
4. 1500 -> 500: distance = 1000
5. 500 -> 8000: distance = 7500
Total seek distance = 200 + 300 + 1500 + 1000 + 7500 = 10,500 tracks
'''

def get_reference_answer() -> str:
    return f"Answer: {EXPECTED_ANSWER}\n\nDerivation:\n{DERIVATION}"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)


if __name__ == "__main__":
    print(get_reference_answer())
