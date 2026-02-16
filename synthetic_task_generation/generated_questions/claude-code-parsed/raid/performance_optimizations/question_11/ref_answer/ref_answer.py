#!/usr/bin/env python3
"""
Reference answer for: RAID Write Batching
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void batcher_init(struct write_batcher *wb) {
    memset(wb, 0, sizeof(struct write_batcher));
    wb->batch_count = 0;
    wb->logical_writes = 0;
    wb->parity_calcs = 0;
    wb->flushes = 0;
}

static int find_pending(struct write_batcher *wb, int stripe, int disk) {
    for (int i = 0; i < wb->batch_count; i++) {
        if (wb->batch[i].valid &&
            wb->batch[i].stripe == stripe &&
            wb->batch[i].disk == disk) {
            return i;
        }
    }
    return -1;
}

int batcher_write(struct write_batcher *wb, int stripe, int disk, uint8_t *data) {
    wb->logical_writes++;

    /* Check if we already have a pending write for this location */
    int idx = find_pending(wb, stripe, disk);
    if (idx >= 0) {
        /* Update existing pending write - no new entry needed */
        memcpy(wb->batch[idx].data, data, BLOCK_SIZE);
        return 0;
    }

    /* Check if batch is full */
    if (wb->batch_count >= MAX_BATCH) {
        batcher_flush(wb);
    }

    /* Add to batch */
    idx = wb->batch_count++;
    wb->batch[idx].stripe = stripe;
    wb->batch[idx].disk = disk;
    memcpy(wb->batch[idx].data, data, BLOCK_SIZE);
    wb->batch[idx].valid = true;

    return 0;
}

int batcher_flush(struct write_batcher *wb) {
    if (wb->batch_count == 0) return 0;

    /* Group writes by stripe */
    int stripes_seen[MAX_BATCH];
    int stripe_count = 0;

    for (int i = 0; i < wb->batch_count; i++) {
        if (!wb->batch[i].valid) continue;

        int stripe = wb->batch[i].stripe;
        bool seen = false;

        for (int j = 0; j < stripe_count; j++) {
            if (stripes_seen[j] == stripe) {
                seen = true;
                break;
            }
        }

        if (!seen) {
            stripes_seen[stripe_count++] = stripe;
        }
    }

    /* One parity calc per unique stripe */
    wb->parity_calcs += stripe_count;
    wb->flushes++;

    /* Clear batch */
    for (int i = 0; i < wb->batch_count; i++) {
        wb->batch[i].valid = false;
    }
    wb->batch_count = 0;

    return stripe_count;
}

double get_parity_efficiency(struct write_batcher *wb) {
    if (wb->logical_writes == 0) return 0.0;
    return (double)wb->parity_calcs / wb->logical_writes;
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
