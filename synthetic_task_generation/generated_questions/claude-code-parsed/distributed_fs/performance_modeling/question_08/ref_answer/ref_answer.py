#!/usr/bin/env python3
"""
Reference answer for: NFS RPC Expected Latency with Retries
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer():
    # Parameters
    rtt = 4  # ms
    processing = 1  # ms
    loss_prob = 0.05
    timeout = 10  # ms
    max_retries = 3

    success_prob = 1 - loss_prob  # 0.95
    base_time = rtt + processing  # 5 ms

    expected_latency = 0

    # With max 4 attempts (initial + 3 retries):
    for attempt in range(1, 5):
        p_success = (loss_prob ** (attempt - 1)) * success_prob
        time_if_success = (attempt - 1) * timeout + base_time
        expected_latency += p_success * time_if_success

    # Try 1: 0.95 * 5 = 4.75
    # Try 2: 0.05 * 0.95 * 15 = 0.7125
    # Try 3: 0.0025 * 0.95 * 25 = 0.059375
    # Try 4: 0.000125 * 0.95 * 35 = 0.00416
    # Total ~= 5.53 ms

    return round(expected_latency, 2)

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=float(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
