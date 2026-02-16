#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 03: Journal Size Optimization

Answer Derivation:
    Formulas from code:
    - blocks_per_second = 1000 * 5 = 5000 blocks/s
    - blocks_per_checkpoint = 5000 * 5 = 25000 blocks
    - min_journal_blocks = 25000 / 0.75 = 33333 blocks
    - min_journal_mb = 33333 * 4 / 1024 = 130.2 MB
    - recommended_journal_mb = next power of 2 after 130.2 = 256 MB
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return "256"

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))


if __name__ == "__main__":
    print(get_reference_answer())
