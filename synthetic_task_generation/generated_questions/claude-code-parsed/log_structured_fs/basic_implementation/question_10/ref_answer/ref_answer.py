#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 10: LFS Efficiency Calculator
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void eff_init(LFSEfficiency *e, size_t seg_size, size_t blk_size, double bw_mbps) {
    e->segment_size = seg_size;
    e->block_size = blk_size;
    e->disk_bandwidth_mbps = bw_mbps;
}

double eff_write_cost(LFSEfficiency *e, double utilization) {
    /* Write cost: 2 / (1 - utilization) */
    if (utilization >= 1.0) {
        return INFINITY;
    }
    return 2.0 / (1.0 - utilization);
}

double eff_bandwidth(LFSEfficiency *e, double utilization) {
    /* Effective bandwidth = raw_bandwidth / write_cost */
    double cost = eff_write_cost(e, utilization);
    if (cost == 0.0 || isinf(cost)) {
        return 0.0;
    }
    return e->disk_bandwidth_mbps / cost;
}

double eff_cleaning_overhead(double live_ratio) {
    /* Cleaning overhead: (1 + live_ratio) / (1 - live_ratio) */
    if (live_ratio >= 1.0) {
        return INFINITY;
    }
    return (1.0 + live_ratio) / (1.0 - live_ratio);
}

double eff_segment_time_ms(LFSEfficiency *e, int num_blocks) {
    /* Calculate segment write time in milliseconds */
    /* bytes = num_blocks * block_size */
    /* time_sec = bytes / (bandwidth_mbps * 1024 * 1024) */
    /* time_ms = time_sec * 1000 */
    double bytes = (double)num_blocks * (double)e->block_size;
    double bytes_per_sec = e->disk_bandwidth_mbps * 1024.0 * 1024.0;
    double time_sec = bytes / bytes_per_sec;
    return time_sec * 1000.0;
}

double eff_optimal_utilization(double target_bw_ratio) {
    /* Effective bandwidth ratio = 1 / write_cost = (1 - u) / 2 */
    /* So: target_bw_ratio = (1 - u) / 2 */
    /* u = 1 - 2 * target_bw_ratio */
    double u = 1.0 - 2.0 * target_bw_ratio;
    if (u < 0.0) u = 0.0;
    if (u > 1.0) u = 1.0;
    return u;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
