#!/usr/bin/env python3
"""
Reference answer for: NFS Attribute Cache Timeout Impact on GETATTR Traffic
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

import math

def get_reference_answer():
    # Parameters
    old_timeout = 30  # seconds
    new_timeout = 60  # seconds

    # GETATTRs per file per minute with old timeout
    old_getattrs = math.ceil(60 / old_timeout)  # ceil(60/30) = 2

    # GETATTRs per file per minute with new timeout
    new_getattrs = math.ceil(60 / new_timeout)  # ceil(60/60) = 1

    # Percentage reduction
    reduction = ((old_getattrs - new_getattrs) / old_getattrs) * 100
    # reduction = (2-1)/2 * 100 = 50%

    return 50.0

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=float(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
