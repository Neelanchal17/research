#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 12: Journal vs No-Journal IOPS

Answer Derivation:
    Formulas from code:
    - iops_no_journal = 10000 / 3 = 3333 IOPS
    - iops_journal_no_batch = 10000 / 6 = 1667 IOPS
    - iops_journal_batched = 10000 / 2.5 = 4000 IOPS
    - batching_improvement = 4000 / 1667 = 2.4x
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return "4000"

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=str(get_reference_answer()))


if __name__ == "__main__":
    print(get_reference_answer())
