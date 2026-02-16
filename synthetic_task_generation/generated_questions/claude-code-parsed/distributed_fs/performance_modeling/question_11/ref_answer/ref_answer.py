#!/usr/bin/env python3
"""
Reference answer for: AFS vs NFS Performance Ratio for Large File Re-read
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer():
    # Parameters
    file_size = 10 * 1024 * 1024  # 10 MB in bytes
    local_disk_speed = 500 * 1024 * 1024  # 500 MB/s in bytes/s
    rtt = 2  # ms
    getattr_processing = 0.2  # ms

    # Local read time in ms
    local_read_time = (file_size / local_disk_speed) * 1000  # 20 ms

    # AFS time for reads 2-5 (4 reads, purely local)
    afs_time = 4 * local_read_time  # 4 * 20 = 80 ms

    # NFS time for reads 2-5 (each needs GETATTR validation)
    getattr_total = rtt + getattr_processing  # 2.2 ms
    nfs_time = 4 * (getattr_total + local_read_time)  # 4 * (2.2 + 20) = 4 * 22.2 = 88.8 ms

    # Ratio
    ratio = nfs_time / afs_time  # 88.8 / 80 = 1.11

    return round(ratio, 2)

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=float(get_reference_answer()))

if __name__ == "__main__":
    print(get_reference_answer())
