#!/usr/bin/env python3
"""
Reference answer for: AFS Callback Break Overhead Calculation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer():
    # Parameters
    num_clients = 200
    send_time = 0.1  # ms
    rtt_ack = 2  # ms

    # Total time = num_clients * (send_time + RTT)
    total_time = num_clients * (send_time + rtt_ack)
    # total_time = 200 * 2.1 = 420 ms

    return 420.0

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=float(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
