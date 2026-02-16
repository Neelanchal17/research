#!/usr/bin/env python3
"""
Reference answer for: RAID Degraded Mode Operations
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void raid5d_init(RAID5Degraded *array) {
    memset(array, 0, sizeof(RAID5Degraded));
    array->failed_disk_id = -1;
    array->degraded = false;
}

int raid5d_fail_disk(RAID5Degraded *array, int disk_id) {
    if (array->degraded) {
        return -1;  /* Cannot fail another disk */
    }
    if (disk_id < 0 || disk_id >= NUM_DISKS) {
        return -1;
    }

    array->disk_failed[disk_id] = true;
    array->failed_disk_id = disk_id;
    array->degraded = true;
    return 0;
}

DegradedIOResult raid5d_read_block(RAID5Degraded *array, int stripe,
                                    int disk, uint8_t *data) {
    DegradedIOResult result = {false, 0, 0, false};

    if (stripe < 0 || stripe >= BLOCKS_PER_DISK ||
        disk < 0 || disk >= NUM_DISKS) {
        return result;
    }

    if (!array->disk_failed[disk]) {
        /* Normal read */
        memcpy(data, array->disks[disk][stripe], BLOCK_SIZE);
        result.reads_performed = 1;
        result.success = true;
        return result;
    }

    /* Reconstruct by XORing all other disks */
    memset(data, 0, BLOCK_SIZE);
    for (int d = 0; d < NUM_DISKS; d++) {
        if (d != disk) {
            for (int i = 0; i < BLOCK_SIZE; i++) {
                data[i] ^= array->disks[d][stripe][i];
            }
            result.reads_performed++;
        }
    }

    result.reconstructed = true;
    result.success = true;
    return result;
}

DegradedIOResult raid5d_write_block(RAID5Degraded *array, int stripe,
                                     int disk, uint8_t *data) {
    DegradedIOResult result = {false, 0, 0, false};

    if (stripe < 0 || stripe >= BLOCKS_PER_DISK ||
        disk < 0 || disk >= NUM_DISKS) {
        return result;
    }

    /* Cannot write to failed disk */
    if (array->disk_failed[disk]) {
        return result;
    }

    /* Read old data for parity update */
    uint8_t old_data[BLOCK_SIZE];
    memcpy(old_data, array->disks[disk][stripe], BLOCK_SIZE);
    result.reads_performed++;

    /* Read old parity (assuming parity on last disk, skip if failed) */
    int parity_disk = NUM_DISKS - 1;  /* Simplified: fixed parity disk */
    uint8_t old_parity[BLOCK_SIZE];

    if (!array->disk_failed[parity_disk]) {
        memcpy(old_parity, array->disks[parity_disk][stripe], BLOCK_SIZE);
        result.reads_performed++;

        /* Compute new parity */
        uint8_t new_parity[BLOCK_SIZE];
        for (int i = 0; i < BLOCK_SIZE; i++) {
            new_parity[i] = old_parity[i] ^ old_data[i] ^ data[i];
        }

        /* Write new parity */
        memcpy(array->disks[parity_disk][stripe], new_parity, BLOCK_SIZE);
        result.writes_performed++;
    }

    /* Write new data */
    memcpy(array->disks[disk][stripe], data, BLOCK_SIZE);
    result.writes_performed++;

    result.success = true;
    return result;
}

bool raid5d_is_degraded(RAID5Degraded *array) {
    return array->degraded;
}

int raid5d_get_failed_disk(RAID5Degraded *array) {
    return array->failed_disk_id;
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
