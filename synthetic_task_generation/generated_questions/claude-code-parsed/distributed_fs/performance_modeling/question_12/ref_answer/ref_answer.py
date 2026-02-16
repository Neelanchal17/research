#!/usr/bin/env python3
"""
Reference answer for: NFS Server Disk I/O Rate Under Load
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer():
    # Parameters
    num_clients = 100
    requests_per_client = 20
    read_fraction = 0.70
    write_fraction = 0.30
    read_cache_hit = 0.60
    write_cache_hit = 0.00

    # Total requests per second
    total_requests = num_clients * requests_per_client  # 2000 req/s

    # Read and write requests
    read_requests = total_requests * read_fraction  # 1400 req/s
    write_requests = total_requests * write_fraction  # 600 req/s

    # Disk I/O operations
    disk_reads = read_requests * (1 - read_cache_hit)  # 1400 * 0.4 = 560 IOPS
    disk_writes = write_requests * (1 - write_cache_hit)  # 600 * 1.0 = 600 IOPS

    total_iops = disk_reads + disk_writes  # 560 + 600 = 1160 IOPS

    return 1160.0

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=float(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
