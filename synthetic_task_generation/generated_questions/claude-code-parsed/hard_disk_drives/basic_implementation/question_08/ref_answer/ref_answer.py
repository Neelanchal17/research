#!/usr/bin/env python3
"""
Reference answer for: Disk Bandwidth Calculator
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void bw_calc_init(DiskBandwidthCalculator* calc, int rpm, double avg_seek_ms, double transfer_rate_mbps) {
    calc->rpm = rpm;
    calc->avg_seek_ms = avg_seek_ms;
    calc->transfer_rate_mbps = transfer_rate_mbps;
}

static double get_rotational_latency(DiskBandwidthCalculator* calc) {
    // Average rotational latency = 1/2 * time for one rotation
    // Time for one rotation = 60000 ms / rpm
    return (60000.0 / calc->rpm) / 2.0;
}

static double get_transfer_time_ms(DiskBandwidthCalculator* calc, int block_size_kb) {
    // Transfer rate is in MB/s, convert to KB/ms
    double kb_per_ms = calc->transfer_rate_mbps * 1000.0 / 1000.0;  // MB/s -> KB/ms
    return block_size_kb / kb_per_ms;
}

static double get_random_io_time_ms(DiskBandwidthCalculator* calc, int block_size_kb) {
    double seek = calc->avg_seek_ms;
    double rotation = get_rotational_latency(calc);
    double transfer = get_transfer_time_ms(calc, block_size_kb);
    return seek + rotation + transfer;
}

double bw_calc_sequential_bandwidth(DiskBandwidthCalculator* calc, int block_size_kb) {
    // For sequential I/O, effective bandwidth is close to transfer rate
    // since seek and rotation are amortized over many blocks
    // Simplified: return transfer rate (assuming large sequential access)
    return calc->transfer_rate_mbps;
}

double bw_calc_random_bandwidth(DiskBandwidthCalculator* calc, int block_size_kb) {
    // Random bandwidth = block_size / time_per_io
    double io_time_ms = get_random_io_time_ms(calc, block_size_kb);
    double io_time_s = io_time_ms / 1000.0;
    double block_size_mb = block_size_kb / 1024.0;
    return block_size_mb / io_time_s;
}

double bw_calc_iops(DiskBandwidthCalculator* calc, int block_size_kb, bool is_sequential) {
    if (is_sequential) {
        // Sequential IOPS = transfer_rate / block_size
        double transfer_rate_kbps = calc->transfer_rate_mbps * 1024.0;  // MB/s to KB/s
        return transfer_rate_kbps / block_size_kb;
    } else {
        // Random IOPS = 1000 / io_time_ms
        double io_time_ms = get_random_io_time_ms(calc, block_size_kb);
        return 1000.0 / io_time_ms;
    }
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
