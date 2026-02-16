#!/usr/bin/env python3
"""
Reference answer for: NFS Bandwidth Utilization for File Transfers
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer():
    # Parameters
    link_capacity_gbps = 1
    file_size = 64 * 1024  # 64 KB in bytes
    rtt = 1  # ms
    processing = 0.5  # ms

    # Link capacity in bytes per second
    link_capacity_bps = link_capacity_gbps * 1000 * 1000 * 1000 / 8  # 125,000,000 bytes/s

    # Time per file transfer in seconds
    transfer_time = (rtt + processing) / 1000  # 1.5 ms = 0.0015 s

    # Effective throughput in bytes per second
    effective_throughput = file_size / transfer_time  # 65536 / 0.0015 = 43,690,666.67 bytes/s

    # Utilization percentage
    utilization = (effective_throughput / link_capacity_bps) * 100
    # utilization = (43690666.67 / 125000000) * 100 = 34.95%

    return round(utilization, 2)

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=float(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
