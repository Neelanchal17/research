#!/usr/bin/env python3
"""
Reference answer for: RAID Rebuild Process
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void raid_init_test_data(RAIDArray *array) {
    memset(array->disk_failed, 0, sizeof(array->disk_failed));
    array->failed_disk = -1;

    /* Initialize data disks with pattern */
    for (int d = 0; d < NUM_DISKS - 1; d++) {
        for (int b = 0; b < BLOCKS_PER_DISK; b++) {
            for (int i = 0; i < BLOCK_SIZE; i++) {
                array->data[d][b][i] = (uint8_t)(d * 100 + b + i);
            }
        }
    }

    /* Compute parity (last disk) */
    for (int b = 0; b < BLOCKS_PER_DISK; b++) {
        memset(array->data[NUM_DISKS-1][b], 0, BLOCK_SIZE);
        for (int d = 0; d < NUM_DISKS - 1; d++) {
            for (int i = 0; i < BLOCK_SIZE; i++) {
                array->data[NUM_DISKS-1][b][i] ^= array->data[d][b][i];
            }
        }
    }
}

void raid_fail_disk(RAIDArray *array, int disk_num) {
    array->disk_failed[disk_num] = true;
    array->failed_disk = disk_num;
}

int raid_start_rebuild(RAIDArray *array, int target_disk, RebuildStatus *status) {
    int failed_count = 0;
    for (int d = 0; d < NUM_DISKS; d++) {
        if (array->disk_failed[d]) failed_count++;
    }

    if (failed_count > 1) return -1;  /* Cannot rebuild with 2+ failures */

    status->stripes_total = BLOCKS_PER_DISK;
    status->stripes_rebuilt = 0;
    status->complete = false;
    status->target_disk = target_disk;
    return 0;
}

int raid_rebuild_stripe(RAIDArray *array, int stripe_num, int target_disk) {
    /* Reconstruct by XORing all other disks */
    memset(array->data[target_disk][stripe_num], 0, BLOCK_SIZE);

    for (int d = 0; d < NUM_DISKS; d++) {
        if (d != target_disk) {
            for (int i = 0; i < BLOCK_SIZE; i++) {
                array->data[target_disk][stripe_num][i] ^=
                    array->data[d][stripe_num][i];
            }
        }
    }
    return 0;
}

int raid_rebuild_all(RAIDArray *array, int target_disk, RebuildStatus *status) {
    if (raid_start_rebuild(array, target_disk, status) != 0) {
        return -1;
    }

    for (int s = 0; s < BLOCKS_PER_DISK; s++) {
        raid_rebuild_stripe(array, s, target_disk);
        status->stripes_rebuilt++;
    }

    array->disk_failed[target_disk] = false;
    status->complete = true;
    return 0;
}

bool raid_verify_integrity(RAIDArray *array) {
    for (int b = 0; b < BLOCKS_PER_DISK; b++) {
        uint8_t xor_result[BLOCK_SIZE] = {0};
        for (int d = 0; d < NUM_DISKS; d++) {
            for (int i = 0; i < BLOCK_SIZE; i++) {
                xor_result[i] ^= array->data[d][b][i];
            }
        }
        for (int i = 0; i < BLOCK_SIZE; i++) {
            if (xor_result[i] != 0) return false;
        }
    }
    return true;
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
