#!/usr/bin/env python3
"""
Reference answer for: RAID-5 Write Optimization
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void optimizer_init(struct raid5_optimizer *opt) {
    opt->total_disk_reads = 0;
    opt->total_disk_writes = 0;
    opt->logical_writes = 0;
}

int write_stripe_optimized(struct raid5_optimizer *opt,
                           struct raid5_stripe *stripe,
                           int disk_num, uint8_t *new_data) {
    opt->logical_writes++;
    opt->total_disk_reads += 2;
    for (int i = 0; i < BLOCK_SIZE; i++) {
        stripe->parity[i] ^= stripe->data[disk_num][i];
        stripe->parity[i] ^= new_data[i];
    }
    memcpy(stripe->data[disk_num], new_data, BLOCK_SIZE);
    opt->total_disk_writes += 2;
    return 0;
}

double optimizer_get_write_amplification(struct raid5_optimizer *opt) {
    if (opt->logical_writes == 0) return 0.0;
    return (double)opt->total_disk_writes / opt->logical_writes;
}
'''

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
