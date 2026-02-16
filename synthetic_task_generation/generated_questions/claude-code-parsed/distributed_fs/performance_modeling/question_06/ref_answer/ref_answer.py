#!/usr/bin/env python3
"""
Reference answer for: Write-back vs Write-through Latency Comparison
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer():
    # Parameters
    num_writes = 100
    block_size = 4096  # 4 KB
    rtt = 5  # ms
    server_processing = 1  # ms per block
    local_disk_time = 0.1  # ms per block
    bandwidth = 100 * 1024 * 1024  # 100 MB/s in bytes/s

    # Write-through latency
    write_through_time = num_writes * (rtt + server_processing)
    # write_through_time = 100 * 6 = 600 ms

    # Write-back latency
    total_data = num_writes * block_size  # 400 KB
    transfer_time_ms = (total_data / bandwidth) * 1000  # ~3.9 ms

    # Write phase: local writes
    local_writes = num_writes * local_disk_time  # 10 ms

    # Close phase: RTT + transfer + server processing
    write_back_time = local_writes + rtt + transfer_time_ms + (num_writes * server_processing)
    # write_back_time = 10 + 5 + 3.9 + 100 = 118.9 ms

    ratio = write_through_time / write_back_time
    # ratio = 600 / 118.9 ~= 5.05

    return round(ratio, 2)

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=float(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
