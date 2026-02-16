#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Performance Optimization - Question 08
"""

REFERENCE_IMPLEMENTATION = '''
void tbuf_init(TRIMBuffer *tb, int batch_size, int timeout_ms) {
    tb->batch_size = batch_size;
    tb->timeout_ms = timeout_ms;
    tb->pending_count = 0;
    tb->batches_sent = 0;
    tb->total_trims = 0;
    tb->pending = (int *)malloc(batch_size * sizeof(int));
    tb->timestamps = (int *)malloc(batch_size * sizeof(int));
}

void tbuf_submit(TRIMBuffer *tb, int lba, int timestamp) {
    if (tb->pending_count < tb->batch_size) {
        tb->pending[tb->pending_count] = lba;
        tb->timestamps[tb->pending_count] = timestamp;
        tb->pending_count++;
        tb->total_trims++;
    }
}

int tbuf_process(TRIMBuffer *tb, int current_time) {
    if (tb->pending_count == 0) return 0;

    // Process if batch is full or timeout exceeded
    bool should_process = (tb->pending_count >= tb->batch_size);
    if (!should_process && tb->pending_count > 0) {
        int oldest = tb->timestamps[0];
        if (current_time - oldest >= tb->timeout_ms) {
            should_process = true;
        }
    }

    if (should_process) {
        int processed = tb->pending_count;
        tb->pending_count = 0;
        tb->batches_sent++;
        return processed;
    }
    return 0;
}

double tbuf_get_efficiency(TRIMBuffer *tb) {
    if (tb->batches_sent == 0) return 0.0;
    return (double)tb->total_trims / (tb->batches_sent * tb->batch_size);
}

double tbuf_get_avg_latency(TRIMBuffer *tb) {
    // Average latency proportional to batch wait time
    return (double)tb->timeout_ms / 2.0;
}

void tbuf_destroy(TRIMBuffer *tb) {
    if (tb->pending) free(tb->pending);
    if (tb->timestamps) free(tb->timestamps);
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
