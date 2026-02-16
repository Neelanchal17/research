#!/usr/bin/env python3
"""
Reference answer for: RAID Deferred Parity Update
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void deferred_init(DeferredRAID *array) {
    memset(array, 0, sizeof(DeferredRAID));
    array->pending_count = 0;
    array->parity_updates_saved = 0;
    array->total_writes = 0;

    for (int s = 0; s < NUM_STRIPES; s++) {
        array->stripe_dirty[s] = false;
    }
}

int deferred_write(DeferredRAID *array, int stripe, int disk, uint8_t *data) {
    if (stripe < 0 || stripe >= NUM_STRIPES ||
        disk < 0 || disk >= NUM_DISKS - 1) {  /* Can't write to parity disk */
        return -1;
    }

    if (array->pending_count >= MAX_PENDING) {
        /* Flush oldest stripe first */
        if (array->pending_count > 0) {
            int oldest_stripe = array->pending[0].stripe;
            deferred_flush_stripe(array, oldest_stripe);
        }
    }

    /* Check if already have pending write for this location */
    for (int i = 0; i < array->pending_count; i++) {
        if (array->pending[i].stripe == stripe &&
            array->pending[i].disk == disk) {
            /* Update existing pending write */
            memcpy(array->pending[i].data, data, BLOCK_SIZE);
            return 0;
        }
    }

    /* Add new pending write */
    int idx = array->pending_count++;
    array->pending[idx].stripe = stripe;
    array->pending[idx].disk = disk;
    memcpy(array->pending[idx].data, data, BLOCK_SIZE);

    array->stripe_dirty[stripe] = true;
    array->total_writes++;

    return 0;
}

int deferred_flush_stripe(DeferredRAID *array, int stripe) {
    if (!array->stripe_dirty[stripe]) {
        return 0;  /* Nothing to flush */
    }

    int writes_in_stripe = 0;

    /* Apply all pending writes for this stripe */
    for (int i = 0; i < array->pending_count; i++) {
        if (array->pending[i].stripe == stripe) {
            int disk = array->pending[i].disk;
            memcpy(array->disks[disk][stripe], array->pending[i].data,
                   BLOCK_SIZE);
            writes_in_stripe++;
        }
    }

    /* Compute parity once for entire stripe */
    int parity_disk = NUM_DISKS - 1;
    memset(array->disks[parity_disk][stripe], 0, BLOCK_SIZE);

    for (int d = 0; d < NUM_DISKS - 1; d++) {
        for (int i = 0; i < BLOCK_SIZE; i++) {
            array->disks[parity_disk][stripe][i] ^=
                array->disks[d][stripe][i];
        }
    }

    /* Track saved updates: if we batched N writes, we saved N-1 parity updates */
    if (writes_in_stripe > 1) {
        array->parity_updates_saved += writes_in_stripe - 1;
    }

    /* Remove flushed entries from pending */
    int new_count = 0;
    for (int i = 0; i < array->pending_count; i++) {
        if (array->pending[i].stripe != stripe) {
            array->pending[new_count++] = array->pending[i];
        }
    }
    array->pending_count = new_count;

    array->stripe_dirty[stripe] = false;

    return writes_in_stripe;
}

int deferred_flush_all(DeferredRAID *array) {
    int total_flushed = 0;

    for (int s = 0; s < NUM_STRIPES; s++) {
        if (array->stripe_dirty[s]) {
            total_flushed += deferred_flush_stripe(array, s);
        }
    }

    return total_flushed;
}

int deferred_pending_count(DeferredRAID *array, int stripe) {
    int count = 0;
    for (int i = 0; i < array->pending_count; i++) {
        if (array->pending[i].stripe == stripe) {
            count++;
        }
    }
    return count;
}

int deferred_updates_saved(DeferredRAID *array) {
    return array->parity_updates_saved;
}

bool deferred_parity_valid(DeferredRAID *array, int stripe) {
    return !array->stripe_dirty[stripe];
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
