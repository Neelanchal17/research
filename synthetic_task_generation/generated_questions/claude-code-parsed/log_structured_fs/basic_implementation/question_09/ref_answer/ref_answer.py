#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 9: Write Buffer with Threshold
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void wbuf_init(WriteBuffer *wb, size_t segment_size, size_t block_size, double threshold) {
    wb->segment_size = segment_size;
    wb->block_size = block_size;
    wb->max_blocks = (segment_size / block_size) - 1;  /* Reserve 1 for segment summary */
    wb->pending_count = 0;
    wb->flush_threshold = threshold;

    for (size_t i = 0; i < MAX_PENDING_BLOCKS; i++) {
        wb->pending[i].valid = false;
    }
}

bool wbuf_add_data(WriteBuffer *wb, int inode_num, int block_num) {
    if (wb->pending_count >= wb->max_blocks) {
        return false;
    }

    for (size_t i = 0; i < MAX_PENDING_BLOCKS; i++) {
        if (!wb->pending[i].valid) {
            wb->pending[i].inode_num = inode_num;
            wb->pending[i].block_num = block_num;
            wb->pending[i].is_inode = false;
            wb->pending[i].valid = true;
            wb->pending_count++;
            return true;
        }
    }
    return false;
}

bool wbuf_add_inode(WriteBuffer *wb, int inode_num) {
    if (wb->pending_count >= wb->max_blocks) {
        return false;
    }

    for (size_t i = 0; i < MAX_PENDING_BLOCKS; i++) {
        if (!wb->pending[i].valid) {
            wb->pending[i].inode_num = inode_num;
            wb->pending[i].block_num = -1;
            wb->pending[i].is_inode = true;
            wb->pending[i].valid = true;
            wb->pending_count++;
            return true;
        }
    }
    return false;
}

bool wbuf_needs_flush(WriteBuffer *wb) {
    double util = wbuf_get_utilization(wb);
    return util >= wb->flush_threshold;
}

size_t wbuf_get_pending(WriteBuffer *wb) {
    return wb->pending_count;
}

double wbuf_get_utilization(WriteBuffer *wb) {
    if (wb->max_blocks == 0) {
        return 0.0;
    }
    return (double)wb->pending_count / (double)wb->max_blocks;
}

size_t wbuf_flush(WriteBuffer *wb) {
    size_t flushed = wb->pending_count;

    for (size_t i = 0; i < MAX_PENDING_BLOCKS; i++) {
        wb->pending[i].valid = false;
    }
    wb->pending_count = 0;

    return flushed;
}

int wbuf_cancel_inode(WriteBuffer *wb, int inode_num) {
    int cancelled = 0;

    for (size_t i = 0; i < MAX_PENDING_BLOCKS; i++) {
        if (wb->pending[i].valid && wb->pending[i].inode_num == inode_num) {
            wb->pending[i].valid = false;
            wb->pending_count--;
            cancelled++;
        }
    }

    return cancelled;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
