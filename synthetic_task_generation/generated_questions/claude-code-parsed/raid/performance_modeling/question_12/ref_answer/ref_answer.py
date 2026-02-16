#!/usr/bin/env python3
"""
Reference answer for: RAID-6 Reliability Calculation

Answer Derivation:
Formulas from code:
- mttr_years = 24 / (365 * 24) = 1/365 = 0.00274 years
- p_first = 10 * 0.02 = 0.2
- p_second_given_first = 9 * 0.02 * 0.00274 = 4.93e-4
- p_third_given_two = 8 * 0.02 * 0.00274 = 4.38e-4
- data_loss_prob = 0.2 * 4.93e-4 * 4.38e-4 = 4.32e-8
- nines = -log10(4.32e-8) = 7.36 ≈ 7 nines
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "7 nines"

def get_reference_answer() -> str:
    """Return the reference answer."""
    return EXPECTED_ANSWER


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))

if __name__ == "__main__":
    print(f"Answer: {get_reference_answer()}")
