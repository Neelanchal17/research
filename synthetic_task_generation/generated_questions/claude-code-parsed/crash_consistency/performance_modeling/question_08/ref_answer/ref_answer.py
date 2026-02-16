#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 08: Copy-on-Write Space Overhead

Answer Derivation:
    Formulas from code:
    - blocks_per_minute = 100 * 60 = 6000 blocks/min
    - max_blocks_retained = 6000 * 10 = 60000 blocks
    - space_overhead_mb = 60000 * 4 / 1024 = 234.4 MB
    - space_overhead_pct = 234.4 / 1024 * 100 = 22.9%
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return "23"

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))


if __name__ == "__main__":
    print(get_reference_answer())
