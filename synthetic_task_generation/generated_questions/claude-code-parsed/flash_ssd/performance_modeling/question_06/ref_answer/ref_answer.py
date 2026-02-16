#!/usr/bin/env python3
"""
Reference answer for: Performance Modeling Question 6: Channel Utilization and Bandwidth

Answer Derivation:
Formulas from code:
- nand_read_throughput = 16 KB / 40 us * 1000 = 400 MB/s per channel
- 400 MB/s < 800 MB/s (channel rate), so NAND is the bottleneck
- effective_read_bw = 400 MB/s per channel
- total_read_bandwidth = 400 * 8 = 3200 MB/s
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "3200 MB/s"

def get_reference_answer() -> str:
    return EXPECTED_ANSWER

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)

if __name__ == "__main__":
    print(get_reference_answer())
