#!/usr/bin/env python3
"""
Reference answer for: Write Coalescing Optimizer
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
static uint8_t data_buffers[MAX_PENDING][BLOCK_SIZE];
static int buffer_idx = 0;

void wc_init(WriteCoalescer *wc) {
    memset(wc, 0, sizeof(WriteCoalescer));
    buffer_idx = 0;
}

void wc_add_write(WriteCoalescer *wc, uint64_t block_id, const uint8_t *data, size_t len) {
    if (wc->pending_count >= MAX_PENDING) return;
    WriteExtent *e = &wc->pending[wc->pending_count++];
    e->start_block = block_id;
    e->block_count = 1;
    e->data = data_buffers[buffer_idx++ % MAX_PENDING];
    memcpy(e->data, data, len < BLOCK_SIZE ? len : BLOCK_SIZE);
    wc->total_writes++;
}

static int compare_extents(const void *a, const void *b) {
    const WriteExtent *ea = (const WriteExtent*)a;
    const WriteExtent *eb = (const WriteExtent*)b;
    if (ea->start_block < eb->start_block) return -1;
    if (ea->start_block > eb->start_block) return 1;
    return 0;
}

int wc_flush(WriteCoalescer *wc, WriteExtent *out_extents, int max_extents) {
    if (wc->pending_count == 0) return 0;

    // Sort by block_id
    qsort(wc->pending, wc->pending_count, sizeof(WriteExtent), compare_extents);

    int out_count = 0;
    out_extents[out_count] = wc->pending[0];

    for (int i = 1; i < wc->pending_count && out_count < max_extents; i++) {
        WriteExtent *curr = &wc->pending[i];
        WriteExtent *last = &out_extents[out_count];

        if (curr->start_block == last->start_block + last->block_count) {
            // Coalesce
            last->block_count++;
            wc->coalesced_writes++;
            wc->bytes_saved += BLOCK_SIZE;
        } else {
            out_count++;
            if (out_count < max_extents) {
                out_extents[out_count] = *curr;
            }
        }
    }

    wc->pending_count = 0;
    return out_count + 1;
}

void wc_destroy(WriteCoalescer *wc) {
    // Nothing to free in this implementation
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
