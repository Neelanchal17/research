#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 1: SSD IOPS Calculation

Answer Derivation:
Formulas from code:
- single_channel_iops = 1,000,000 us/s / 50 us = 20,000 IOPS
- max_theoretical_iops = 20,000 * 8 channels = 160,000 IOPS
- With QD32, queue depth (32) >= channels (8), so channels are the bottleneck
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "160000 IOPS"

def get_reference_answer() -> str:
    return EXPECTED_ANSWER

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)

if __name__ == "__main__":
    print(get_reference_answer())
