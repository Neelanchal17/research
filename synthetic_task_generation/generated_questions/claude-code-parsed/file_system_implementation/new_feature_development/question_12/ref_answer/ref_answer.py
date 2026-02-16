#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 12: Delayed Allocation

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void delalloc_init(struct delalloc_state *da) {
    da->pending_count = 0;
    da->reserved_blocks = 0;
    da->allocated_blocks = 0;
    for (int i = 0; i < MAX_PENDING; i++) {
        da->pending[i].valid = false;
    }
}

int delalloc_reserve(struct delalloc_state *da, int file_id, uint32_t offset, const void *data, uint32_t len) {
    for (int i = 0; i < MAX_PENDING; i++) {
        if (!da->pending[i].valid) {
            da->pending[i].file_id = file_id;
            da->pending[i].offset = offset;
            da->pending[i].length = len;
            if (data && len <= BLOCK_SIZE) {
                memcpy(da->pending[i].data, data, len);
            }
            da->pending[i].valid = true;
            da->pending_count++;
            da->reserved_blocks++;
            return 0;
        }
    }
    return -1;
}

int delalloc_flush(struct delalloc_state *da, int file_id) {
    int flushed = 0;
    for (int i = 0; i < MAX_PENDING; i++) {
        if (da->pending[i].valid && da->pending[i].file_id == file_id) {
            da->pending[i].valid = false;
            da->pending_count--;
            da->reserved_blocks--;
            da->allocated_blocks++;
            flushed++;
        }
    }
    return flushed;
}

int delalloc_flush_all(struct delalloc_state *da) {
    int flushed = 0;
    for (int i = 0; i < MAX_PENDING; i++) {
        if (da->pending[i].valid) {
            da->pending[i].valid = false;
            da->pending_count--;
            da->reserved_blocks--;
            da->allocated_blocks++;
            flushed++;
        }
    }
    return flushed;
}

uint32_t delalloc_pending_blocks(struct delalloc_state *da, int file_id) {
    uint32_t count = 0;
    for (int i = 0; i < MAX_PENDING; i++) {
        if (da->pending[i].valid && da->pending[i].file_id == file_id) {
            count++;
        }
    }
    return count;
}

uint32_t delalloc_total_reserved(struct delalloc_state *da) {
    return da->reserved_blocks;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
