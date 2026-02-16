#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 2: Segment Buffer Management
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void segbuf_init(SegmentBuffer *buf, uint8_t *data_storage, int *sum_inode,
                 int *sum_offset, size_t segment_size, size_t block_size) {
    buf->data = data_storage;
    buf->summary_inode = sum_inode;
    buf->summary_offset = sum_offset;
    buf->segment_size = segment_size;
    buf->block_size = block_size;
    buf->blocks_per_segment = segment_size / block_size;
    buf->max_data_blocks = buf->blocks_per_segment - 1;  /* Reserve 1 for segment summary */
    buf->used_blocks = 0;

    /* Initialize summary arrays */
    for (size_t i = 0; i < buf->blocks_per_segment; i++) {
        buf->summary_inode[i] = -1;
        buf->summary_offset[i] = -1;
    }
}

int segbuf_add_data(SegmentBuffer *buf, int inode_num, int block_offset,
                    const uint8_t *data, size_t len) {
    if (buf->used_blocks >= buf->max_data_blocks) {
        return -1;
    }

    size_t slot = buf->used_blocks;
    size_t copy_len = len < buf->block_size ? len : buf->block_size;

    memcpy(buf->data + slot * buf->block_size, data, copy_len);
    buf->summary_inode[slot] = inode_num;
    buf->summary_offset[slot] = block_offset;
    buf->used_blocks++;

    return (int)slot;
}

int segbuf_add_inode(SegmentBuffer *buf, int inode_num, const uint8_t *data, size_t len) {
    if (buf->used_blocks >= buf->max_data_blocks) {
        return -1;
    }

    size_t slot = buf->used_blocks;
    size_t copy_len = len < buf->block_size ? len : buf->block_size;

    memcpy(buf->data + slot * buf->block_size, data, copy_len);
    buf->summary_inode[slot] = inode_num;
    buf->summary_offset[slot] = -1;  /* -1 indicates this is an inode block */
    buf->used_blocks++;

    return (int)slot;
}

bool segbuf_is_full(SegmentBuffer *buf) {
    return buf->used_blocks >= buf->max_data_blocks;
}

size_t segbuf_get_used(SegmentBuffer *buf) {
    return buf->used_blocks;
}

size_t segbuf_flush(SegmentBuffer *buf) {
    size_t flushed = buf->used_blocks;
    buf->used_blocks = 0;

    /* Reset summary arrays */
    for (size_t i = 0; i < buf->blocks_per_segment; i++) {
        buf->summary_inode[i] = -1;
        buf->summary_offset[i] = -1;
    }

    return flushed;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
