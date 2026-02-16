#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 11: Durability vs Performance Tradeoff

Answer Derivation:
    Formulas from code:
    - interval_sec = 100 / 1000 = 0.1 seconds
    - writes_in_interval = 1000 * 0.1 = 100 writes
    - data_at_risk = 100 * 4 = 400 KB
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return "400"

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))


if __name__ == "__main__":
    print(get_reference_answer())
