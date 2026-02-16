#!/usr/bin/env python3
"""
Reference answer for: Disk I/O Time Calculator
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void disk_calc_init(DiskIOCalculator* calc, int rpm, double avg_seek_ms, double transfer_rate_mbps) {
    calc->rpm = rpm;
    calc->avg_seek_ms = avg_seek_ms;
    calc->transfer_rate_mbps = transfer_rate_mbps;
}

double disk_calc_rotational_latency(DiskIOCalculator* calc) {
    // Average rotational latency = 1/2 * time for one rotation
    // Time for one rotation = 60000 ms / rpm
    return (60000.0 / calc->rpm) / 2.0;
}

double disk_calc_transfer_time(DiskIOCalculator* calc, int size_bytes) {
    // Transfer rate is in MB/s, convert to bytes/ms
    // MB/s = 1,000,000 bytes per 1000 ms = 1000 bytes/ms
    double bytes_per_ms = calc->transfer_rate_mbps * 1000.0;
    return size_bytes / bytes_per_ms;
}

double disk_calc_random_io_time(DiskIOCalculator* calc, int size_bytes) {
    // Random I/O = seek time + rotational latency + transfer time
    double seek = calc->avg_seek_ms;
    double rotation = disk_calc_rotational_latency(calc);
    double transfer = disk_calc_transfer_time(calc, size_bytes);
    return seek + rotation + transfer;
}

double disk_calc_sequential_io_time(DiskIOCalculator* calc, int size_bytes, int num_blocks) {
    // First block pays full seek + rotation, rest is just transfer
    double first_block_time = disk_calc_random_io_time(calc, size_bytes);
    double remaining_transfer = disk_calc_transfer_time(calc, size_bytes) * (num_blocks - 1);
    return first_block_time + remaining_transfer;
}
'''

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)


if __name__ == "__main__":
    print(get_reference_answer())
