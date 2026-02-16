#!/usr/bin/env python3
"""
Reference answer for: SCAN Algorithm Seek Distance
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "338"

DERIVATION = '''
Using SCAN starting at track 50, moving toward track 199:
- Phase 1 (upward): 50 -> 80 -> 120 -> 170 -> 190 -> 199
  Distance: 199 - 50 = 149 tracks
- Phase 2 (downward): 199 -> 30 -> 10
  Distance: 199 - 10 = 189 tracks
- Total seek distance: 149 + 189 = 338 tracks
'''

def get_reference_answer() -> str:
    return f"Answer: {EXPECTED_ANSWER}\n\nDerivation:\n{DERIVATION}"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)


if __name__ == "__main__":
    print(get_reference_answer())
