#!/usr/bin/env python3
"""
Reference answer for: AFS vs NFS File Fetch Time Comparison
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer():
    # Parameters
    file_size = 1048576  # 1 MB in bytes
    nfs_block_size = 8192  # 8 KB
    rtt = 3  # ms
    bandwidth = 100 * 1024 * 1024  # 100 MB/s in bytes/s
    server_processing = 0.2  # ms

    num_blocks = file_size // nfs_block_size  # 128 blocks

    # Transfer time in ms
    transfer_time = (file_size / bandwidth) * 1000  # ~10 ms

    # AFS time: 1 RTT + 1 processing + transfer
    afs_time = rtt + server_processing + transfer_time
    # afs_time = 3 + 0.2 + 10 = 13.2 ms

    # NFS time: num_blocks * (RTT + processing) + transfer
    nfs_time = num_blocks * (rtt + server_processing) + transfer_time
    # nfs_time = 128 * 3.2 + 10 = 409.6 + 10 = 419.6 ms

    ratio = nfs_time / afs_time
    # ratio = 419.6 / 13.95 ~= 30.07

    return round(nfs_time / afs_time, 2)

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=float(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
