#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 4: SSD Endurance Calculation

Answer Derivation:
Formulas from code:
- raw_nand_capacity = 500 * 1.20 = 600 GB
- total_nand_writes = 600 * 1000 / 1000 = 600 TB
- tbw_rating = 600 / 2.5 = 240 TBW
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "240 TBW"

def get_reference_answer() -> str:
    return EXPECTED_ANSWER

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)

if __name__ == "__main__":
    print(get_reference_answer())
