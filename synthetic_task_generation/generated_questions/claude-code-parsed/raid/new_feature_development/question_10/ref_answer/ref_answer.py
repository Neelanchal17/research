#!/usr/bin/env python3
"""
Reference answer for: RAID Online Disk Replacement
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void replace_init(ReplaceableRAID *array) {
    memset(array, 0, sizeof(ReplaceableRAID));
    for (int i = 0; i < NUM_DISKS; i++) {
        array->disk_state[i] = DISK_ONLINE;
    }
    array->rebuild_disk = -1;
    array->rebuild_progress = 0;
    array->rebuild_active = false;
}

int replace_fail_disk(ReplaceableRAID *array, int disk) {
    if (disk < 0 || disk >= NUM_DISKS) {
        return -1;
    }
    array->disk_state[disk] = DISK_FAILED;
    return 0;
}

int replace_start(ReplaceableRAID *array, int disk) {
    if (disk < 0 || disk >= NUM_DISKS) {
        return -1;
    }

    array->disk_state[disk] = DISK_REBUILDING;
    array->rebuild_disk = disk;
    array->rebuild_progress = 0;
    array->rebuild_active = true;

    return 0;
}

int replace_rebuild_stripe(ReplaceableRAID *array) {
    if (!array->rebuild_active) {
        return -1;
    }

    int disk = array->rebuild_disk;
    int stripe = array->rebuild_progress;

    if (stripe >= NUM_STRIPES) {
        array->disk_state[disk] = DISK_ONLINE;
        array->rebuild_active = false;
        return 0;
    }

    /* Reconstruct via XOR of all other disks */
    memset(array->disks[disk][stripe], 0, BLOCK_SIZE);
    for (int d = 0; d < NUM_DISKS; d++) {
        if (d != disk) {
            for (int i = 0; i < BLOCK_SIZE; i++) {
                array->disks[disk][stripe][i] ^= array->disks[d][stripe][i];
            }
        }
    }

    array->rebuild_progress++;

    if (array->rebuild_progress >= NUM_STRIPES) {
        array->disk_state[disk] = DISK_ONLINE;
        array->rebuild_active = false;
        return 0;
    }

    return 1;  /* More work to do */
}

int replace_progress(ReplaceableRAID *array) {
    if (NUM_STRIPES == 0) return 0;
    return (array->rebuild_progress * 100) / NUM_STRIPES;
}

bool replace_is_complete(ReplaceableRAID *array) {
    return !array->rebuild_active;
}

int replace_read(ReplaceableRAID *array, int stripe, int disk,
                 uint8_t *output) {
    if (stripe < 0 || stripe >= NUM_STRIPES ||
        disk < 0 || disk >= NUM_DISKS) {
        return -1;
    }

    /* If disk is online and stripe is rebuilt, read directly */
    if (array->disk_state[disk] == DISK_ONLINE) {
        memcpy(output, array->disks[disk][stripe], BLOCK_SIZE);
        return 0;
    }

    /* If rebuilding and stripe already rebuilt, read directly */
    if (array->disk_state[disk] == DISK_REBUILDING &&
        stripe < array->rebuild_progress) {
        memcpy(output, array->disks[disk][stripe], BLOCK_SIZE);
        return 0;
    }

    /* Otherwise reconstruct on-the-fly */
    memset(output, 0, BLOCK_SIZE);
    for (int d = 0; d < NUM_DISKS; d++) {
        if (d != disk && array->disk_state[d] != DISK_FAILED &&
            array->disk_state[d] != DISK_REMOVED) {
            for (int i = 0; i < BLOCK_SIZE; i++) {
                output[i] ^= array->disks[d][stripe][i];
            }
        }
    }

    return 0;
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
