#!/usr/bin/env python3
"""
Reference answer for: RAID Online Array Expansion
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void expand_init(ExpandableRAID *array, int num_disks) {
    memset(array, 0, sizeof(ExpandableRAID));
    array->num_disks = num_disks;
    array->num_stripes = MAX_STRIPES;
    array->state = EXPAND_IDLE;
    array->old_num_disks = num_disks;
    array->stripes_migrated = 0;
}

int expand_start(ExpandableRAID *array) {
    if (array->state != EXPAND_IDLE) {
        return -1;
    }
    if (array->num_disks >= MAX_DISKS) {
        return -1;
    }

    array->old_num_disks = array->num_disks;
    array->num_disks++;
    array->state = EXPAND_IN_PROGRESS;
    array->stripes_migrated = 0;

    /* Initialize new disk to zero */
    memset(array->disks[array->num_disks - 1], 0,
           sizeof(array->disks[0]));

    return 0;
}

int expand_migrate_stripe(ExpandableRAID *array) {
    if (array->state != EXPAND_IN_PROGRESS) {
        return -1;
    }

    if (array->stripes_migrated >= array->num_stripes) {
        array->state = EXPAND_COMPLETE;
        return 0;
    }

    int s = array->stripes_migrated;

    /* Recompute parity for stripe with new disk count */
    int parity_disk = s % array->num_disks;
    memset(array->disks[parity_disk][s], 0, BLOCK_SIZE);

    for (int d = 0; d < array->num_disks; d++) {
        if (d != parity_disk) {
            for (int i = 0; i < BLOCK_SIZE; i++) {
                array->disks[parity_disk][s][i] ^= array->disks[d][s][i];
            }
        }
    }

    array->stripes_migrated++;

    if (array->stripes_migrated >= array->num_stripes) {
        array->state = EXPAND_COMPLETE;
        return 0;
    }

    return 1;
}

int expand_progress(ExpandableRAID *array) {
    if (array->num_stripes == 0) return 0;
    return (array->stripes_migrated * 100) / array->num_stripes;
}

bool expand_is_complete(ExpandableRAID *array) {
    return array->state == EXPAND_COMPLETE ||
           array->stripes_migrated >= array->num_stripes;
}

int expand_read(ExpandableRAID *array, int stripe, int disk, uint8_t *output) {
    if (stripe < 0 || stripe >= array->num_stripes) {
        return -1;
    }

    /* For migrated stripes, use new layout */
    if (stripe < array->stripes_migrated || array->state == EXPAND_COMPLETE) {
        if (disk >= array->num_disks) return -1;
        memcpy(output, array->disks[disk][stripe], BLOCK_SIZE);
    } else {
        /* For non-migrated stripes, use old layout */
        if (disk >= array->old_num_disks) return -1;
        memcpy(output, array->disks[disk][stripe], BLOCK_SIZE);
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
