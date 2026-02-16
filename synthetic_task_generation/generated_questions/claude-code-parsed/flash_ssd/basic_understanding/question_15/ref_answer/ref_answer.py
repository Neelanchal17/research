#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Basic Understanding - Question 15

Answer Derivation:
Wear leveling is essential because:
- Flash cells have limited P/E (program/erase) cycles before failure
- Without wear leveling, frequently written blocks would fail early
- Hot data (frequently updated) would cause uneven wear
- Cold data (rarely changed) could leave some blocks underutilized
- Wear leveling redistributes writes to extend overall SSD lifespan
- Two types: Dynamic (moves hot data) and Static (also moves cold data)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "B"

def get_reference_answer() -> str:
    return f"Answer: {EXPECTED_ANSWER}"

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)

if __name__ == "__main__":
    print(get_reference_answer())
