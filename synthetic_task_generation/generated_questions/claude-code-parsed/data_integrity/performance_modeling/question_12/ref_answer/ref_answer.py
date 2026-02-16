#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 12: Silent Corruption Cost Analysis

Answer Derivation:
    Formulas from code:
    - annual_scrub_cost = 1000 * 12 = $12,000
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return "12000"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
