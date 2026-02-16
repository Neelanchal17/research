#!/usr/bin/env python3
"""
Reference answer for: RAID-10 Striped Mirrors
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
int raid10_init(RAID10Array *array, int num_disks) {
    if (num_disks < 2 || num_disks % 2 != 0 || num_disks > MAX_DISKS) {
        return -1;
    }
    array->num_disks = num_disks;
    array->num_pairs = num_disks / 2;
    memset(array->disk_failed, 0, sizeof(array->disk_failed));
    memset(array->data, 0, sizeof(array->data));
    return 0;
}

int raid10_map(RAID10Array *array, int logical_block, RAID10Location *loc) {
    int capacity = array->num_pairs * BLOCKS_PER_DISK;
    if (logical_block < 0 || logical_block >= capacity) {
        return -1;
    }

    int pair = logical_block % array->num_pairs;
    int offset = logical_block / array->num_pairs;

    loc->primary_disk = pair * 2;
    loc->mirror_disk = pair * 2 + 1;
    loc->offset = offset;
    return 0;
}

int raid10_write(RAID10Array *array, int logical_block, uint8_t *data) {
    RAID10Location loc;
    if (raid10_map(array, logical_block, &loc) != 0) {
        return -1;
    }

    int written = 0;
    if (!array->disk_failed[loc.primary_disk]) {
        memcpy(array->data[loc.primary_disk][loc.offset], data, BLOCK_SIZE);
        written++;
    }
    if (!array->disk_failed[loc.mirror_disk]) {
        memcpy(array->data[loc.mirror_disk][loc.offset], data, BLOCK_SIZE);
        written++;
    }

    return written > 0 ? 0 : -1;
}

int raid10_read(RAID10Array *array, int logical_block, uint8_t *data) {
    RAID10Location loc;
    if (raid10_map(array, logical_block, &loc) != 0) {
        return -1;
    }

    if (!array->disk_failed[loc.primary_disk]) {
        memcpy(data, array->data[loc.primary_disk][loc.offset], BLOCK_SIZE);
        return 0;
    } else if (!array->disk_failed[loc.mirror_disk]) {
        memcpy(data, array->data[loc.mirror_disk][loc.offset], BLOCK_SIZE);
        return 0;
    }

    return -1;  /* Both disks in pair failed */
}

void raid10_fail_disk(RAID10Array *array, int disk_num) {
    if (disk_num >= 0 && disk_num < array->num_disks) {
        array->disk_failed[disk_num] = true;
    }
}

int raid10_get_capacity(RAID10Array *array) {
    return array->num_pairs * BLOCKS_PER_DISK;
}

bool raid10_is_fault_tolerant(RAID10Array *array) {
    /* Check that no mirror pair has both disks failed */
    for (int pair = 0; pair < array->num_pairs; pair++) {
        int primary = pair * 2;
        int mirror = pair * 2 + 1;
        if (array->disk_failed[primary] && array->disk_failed[mirror]) {
            return false;  /* Lost a pair */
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
