#!/usr/bin/env python3
"""
Reference answer for: Transaction Batching Implementation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void batcher_init(TransactionBatcher *b, int max_batch_size, int max_wait_ms) {
    b->max_batch_size = max_batch_size;
    b->batch_count = 0;
    b->current_batch = -1;
}

int batcher_add_transaction(TransactionBatcher *b, int txn_id, int block_id, const uint8_t *data, size_t len) {
    // Create new batch if needed
    if (b->current_batch < 0 || b->batches[b->current_batch].txn_count >= b->max_batch_size) {
        if (b->batch_count >= MAX_BATCHES) return -1;
        b->current_batch = b->batch_count++;
        Batch *batch = &b->batches[b->current_batch];
        batch->batch_id = b->current_batch;
        batch->txn_count = 0;
        batch->committed = false;
    }

    Batch *batch = &b->batches[b->current_batch];
    batch->txn_ids[batch->txn_count++] = txn_id;
    return batch->batch_id;
}

bool batcher_get_batch(TransactionBatcher *b, int batch_id, Batch *out_batch) {
    if (batch_id < 0 || batch_id >= b->batch_count) return false;
    *out_batch = b->batches[batch_id];
    return true;
}

bool batcher_commit_batch(TransactionBatcher *b, int batch_id) {
    if (batch_id < 0 || batch_id >= b->batch_count) return false;
    b->batches[batch_id].committed = true;
    return true;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
