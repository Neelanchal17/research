#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 2: Write Amplification Impact

Answer Derivation:
Formulas from code:
- theoretical_write_iops = 1,000,000 / 100 = 10,000 IOPS
- effective_write_iops = 10,000 / 3.0 = 3,333 IOPS
- WA of 3.0 means each host write causes 3 flash writes
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "3333 IOPS"

def get_reference_answer() -> str:
    return EXPECTED_ANSWER

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)

if __name__ == "__main__":
    print(get_reference_answer())
