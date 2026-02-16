#!/usr/bin/env python3
"""
Reference answer for: NFS Cache Hit Rate Calculation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer():
    # Parameters
    cache_size = 256  # MB
    working_set = 320  # MB
    cold_miss_rate = 5  # percent

    # Since working_set > cache_size:
    # hit_rate = (cache_size / working_set) * (100 - cold_miss_rate)
    hit_rate = (cache_size / working_set) * (100 - cold_miss_rate)
    # hit_rate = (256 / 320) * 95 = 0.8 * 95 = 76.0

    return 76.0

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=float(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
