#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 02: Scrubbing Time Estimation

Answer Derivation:
    Formulas from code:
    - storage_per_disk = 100 / 20 = 5 TB
    - disk_size_mb = 5 * 1024 * 1024 = 5,242,880 MB
    - seconds = 5,242,880 / 200 = 26,214 seconds
    - hours = 26,214 / 3600 = 7.28 hours
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return "7"


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
