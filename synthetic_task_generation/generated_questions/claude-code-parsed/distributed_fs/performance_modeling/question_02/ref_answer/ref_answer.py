#!/usr/bin/env python3
"""
Reference answer for: NFS Path Traversal Latency
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer():
    # Path: /home/users/alice/projects/data/results/output.csv
    # Components to resolve: home, users, alice, projects, data, results, output.csv
    num_lookups = 7
    rtt = 2  # ms
    server_processing = 0.5  # ms

    # Total time = num_lookups * (RTT + server_processing)
    total_time = num_lookups * (rtt + server_processing)
    # total_time = 7 * 2.5 = 17.5 ms

    return 17.5

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=float(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
