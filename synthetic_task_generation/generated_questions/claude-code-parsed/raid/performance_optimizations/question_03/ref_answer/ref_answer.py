#!/usr/bin/env python3
"""
Reference answer for: RAID Full Stripe Write Optimization
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void array_init(struct raid_array *arr) {
    memset(arr, 0, sizeof(struct raid_array));
    arr->disk_reads = 0;
    arr->disk_writes = 0;
    arr->full_stripe_writes = 0;
}

int write_full_stripe_optimized(struct raid_array *arr, int stripe,
                                 uint8_t data[NUM_DATA_DISKS][BLOCK_SIZE]) {
    /* Full stripe write: no reads needed, compute parity from new data */

    /* Write all data blocks */
    for (int d = 0; d < NUM_DATA_DISKS; d++) {
        memcpy(arr->data[d][stripe], data[d], BLOCK_SIZE);
        arr->disk_writes++;
    }

    /* Compute parity directly from new data (no old parity read) */
    memset(arr->parity[stripe], 0, BLOCK_SIZE);
    for (int d = 0; d < NUM_DATA_DISKS; d++) {
        for (int i = 0; i < BLOCK_SIZE; i++) {
            arr->parity[stripe][i] ^= data[d][i];
        }
    }
    arr->disk_writes++;  /* Write parity */

    arr->full_stripe_writes++;
    return 0;
}

double get_write_efficiency(struct raid_array *arr) {
    if (arr->full_stripe_writes == 0) return 0.0;
    return (double)arr->disk_writes / arr->full_stripe_writes;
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
