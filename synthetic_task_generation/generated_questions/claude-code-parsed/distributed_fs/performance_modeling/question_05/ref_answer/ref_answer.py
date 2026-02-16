#!/usr/bin/env python3
"""
Reference answer for: NFS Server Scalability Calculation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer():
    # Parameters
    max_rpcs_per_second = 10000
    rpcs_per_client = 25
    target_utilization = 0.80

    # Maximum clients = (max_RPCs * utilization) / RPCs_per_client
    max_clients = (max_rpcs_per_second * target_utilization) / rpcs_per_client
    # max_clients = (10000 * 0.8) / 25 = 8000 / 25 = 320

    return 320.0

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=float(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
