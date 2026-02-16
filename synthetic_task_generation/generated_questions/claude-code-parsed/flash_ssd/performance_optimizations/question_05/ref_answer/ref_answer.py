#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Performance Optimization - Question 05
"""

REFERENCE_IMPLEMENTATION = '''
void trim_init(TRIMBatcher *tb, int batch_size) {
    tb->batch_size = batch_size;
    tb->pending_count = 0;
    tb->batches_processed = 0;
    tb->total_trims = 0;
    tb->pending_trims = (int *)malloc(batch_size * sizeof(int));
}

void trim_add(TRIMBatcher *tb, int lba) {
    tb->pending_trims[tb->pending_count++] = lba;
    tb->total_trims++;

    // Auto-process batch when full
    if (tb->pending_count >= tb->batch_size) {
        trim_process_batch(tb);
    }
}

int trim_process_batch(TRIMBatcher *tb) {
    if (tb->pending_count == 0) return 0;

    int processed = tb->pending_count;
    tb->pending_count = 0;
    tb->batches_processed++;
    return processed;
}

int trim_flush(TRIMBatcher *tb) {
    return trim_process_batch(tb);
}

double trim_get_efficiency(TRIMBatcher *tb) {
    if (tb->batches_processed == 0) return 0.0;
    // Efficiency = average batch fill rate
    return (double)tb->total_trims / (tb->batches_processed * tb->batch_size);
}

void trim_destroy(TRIMBatcher *tb) {
    if (tb->pending_trims) free(tb->pending_trims);
}
'''

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
