#!/usr/bin/env python3
"""
Reference answer for: Performance Optimizations Question 8: Async I/O Request Batching

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void batch_init(struct io_batch *batch) {
    memset(batch, 0, sizeof(*batch));
    batch->count = 0;
    batch->submitted = 0;
    batch->completed_count = 0;
}

int batch_add(struct io_batch *batch, int fd, uint64_t offset, void *buf, size_t size) {
    if (batch->count >= MAX_BATCH) {
        return -1;  /* Batch full */
    }
    batch->requests[batch->count].fd = fd;
    batch->requests[batch->count].offset = offset;
    batch->requests[batch->count].buffer = buf;
    batch->requests[batch->count].size = size;
    batch->requests[batch->count].completed = 0;
    batch->requests[batch->count].result = 0;
    batch->count++;
    return 0;
}

int batch_submit(struct io_batch *batch) {
    if (batch->count == 0 || batch->submitted) {
        return 0;
    }
    int result = mock_io_submit(batch->requests, batch->count);
    batch->submitted = 1;
    return result;
}

int batch_wait(struct io_batch *batch) {
    if (!batch->submitted) {
        return 0;
    }
    /* Count completed requests */
    batch->completed_count = 0;
    for (int i = 0; i < batch->count; i++) {
        if (batch->requests[i].completed) {
            batch->completed_count++;
        }
    }
    return batch->completed_count;
}

int batch_get_completed(struct io_batch *batch) {
    return batch->completed_count;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
