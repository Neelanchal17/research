#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 9: Over-Provisioning Impact on Write Amplification

Answer Derivation:
Formulas from code:
- utilization = 1 / (1 + 28/100) = 1 / 1.28 = 0.78125 (78%)
- write_amplification = 1 / (1 - 0.78125) = 1 / 0.21875 = 4.57 ≈ 4.55
- Higher OP means lower utilization, reducing GC overhead and WA
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "4.55"

def get_reference_answer() -> str:
    return EXPECTED_ANSWER

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)

if __name__ == "__main__":
    print(get_reference_answer())
