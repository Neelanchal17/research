#!/usr/bin/env python3
"""
Reference answer for: Basic Understanding Question 1: LFS Sequential Write Motivation

Answer Derivation:
LFS was designed to exploit the large gap between sequential and random I/O performance on disk drives. By buffering writes in memory and writing them sequentially to disk in large segments, LFS converts many small random writes into large sequential writes, dramatically improving write throughput. This design was motivated by the observation that sequential writes can be 10-100x faster than random writes on HDDs.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

EXPECTED_ANSWER = "B"

def get_reference_answer() -> str:
    return EXPECTED_ANSWER

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=EXPECTED_ANSWER)

if __name__ == "__main__":
    print(get_reference_answer())
