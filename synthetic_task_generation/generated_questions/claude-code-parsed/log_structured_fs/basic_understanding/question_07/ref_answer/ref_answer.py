#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 7: Garbage Collection Policy

Answer Derivation:
Hot segments contain frequently modified data, so their live blocks are likely to be invalidated soon anyway. Cold segments contain stable, rarely modified data. The optimal cleaning policy treats them differently: hot segments should be cleaned at low utilization (their live data will soon become dead anyway), while cold segments should only be cleaned at higher utilization thresholds (since their live data will likely remain live). This differentiated policy improves overall cleaning efficiency.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "B"

def get_reference_answer() -> str:
    return EXPECTED_ANSWER

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)

if __name__ == "__main__":
    print(get_reference_answer())
