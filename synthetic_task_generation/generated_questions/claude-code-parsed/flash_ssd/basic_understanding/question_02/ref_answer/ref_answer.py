#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Basic Understanding - Question 02

Answer Derivation:
Flash pages have three states:
- INVALID: Page contains obsolete/stale data (was overwritten elsewhere)
- ERASED: Page is empty and ready to be programmed
- VALID: Page contains current, valid data
These states are fundamental to how FTL manages flash storage.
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
