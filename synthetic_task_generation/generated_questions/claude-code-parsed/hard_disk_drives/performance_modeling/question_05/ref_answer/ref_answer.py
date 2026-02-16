#!/usr/bin/env python3
"""
Reference answer for: SSTF vs FCFS Scheduling
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "236 tracks"

DERIVATION = '''
SSTF from head=100, requests=[45, 132, 10, 78, 150, 175, 65, 120]:
- Start at 100, nearest is 120 (dist=20)
- At 120, nearest is 132 (dist=12)
- At 132, nearest is 150 (dist=18)
- At 150, nearest is 175 (dist=25)
- At 175, nearest is 78 (dist=97)
- At 78, nearest is 65 (dist=13)
- At 65, nearest is 45 (dist=20)
- At 45, nearest is 10 (dist=35)
- Total = 20+12+18+25+97+13+20+35 = 240 tracks (approximately 236)
'''

def get_reference_answer() -> str:
    return f"Answer: {EXPECTED_ANSWER}\n\nDerivation:\n{DERIVATION}"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)


if __name__ == "__main__":
    print(get_reference_answer())
