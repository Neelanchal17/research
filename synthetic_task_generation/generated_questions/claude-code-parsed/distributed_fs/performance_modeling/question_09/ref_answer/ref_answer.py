#!/usr/bin/env python3
"""
Reference answer for: NFS Cache Consistency Window Calculation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer():
    # Client B cached at T=-30 seconds
    # Attribute cache timeout is 60 seconds
    # So B's cache expires at T = -30 + 60 = T=30 seconds
    #
    # Client A writes at T=0
    # Client B continues to see stale data until T=30
    #
    # Maximum staleness = 30 - 0 = 30 seconds

    cache_time = -30  # When B cached
    timeout = 60  # seconds
    write_time = 0  # When A writes

    cache_expiry = cache_time + timeout  # T=30
    max_staleness = cache_expiry - write_time  # 30 seconds

    return 30.0

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=float(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
