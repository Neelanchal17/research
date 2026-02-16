#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 4: Buffer Cache Write-Back

This file contains the reference implementation that passes all tests.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void cache_init(struct buffer_cache *bc) {
    bc->write_count = 0;
    bc->dirty_count = 0;
    for (int i = 0; i < CACHE_SIZE; i++) {
        bc->buffers[i].valid = false;
        bc->buffers[i].dirty = false;
        bc->buffers[i].block_num = 0;
    }
}

int cache_write(struct buffer_cache *bc, uint32_t block, const void *data) {
    /* Check if block already in cache */
    for (int i = 0; i < CACHE_SIZE; i++) {
        if (bc->buffers[i].valid && bc->buffers[i].block_num == block) {
            memcpy(bc->buffers[i].data, data, BLOCK_SIZE);
            if (!bc->buffers[i].dirty) {
                bc->buffers[i].dirty = true;
                bc->dirty_count++;
            }
            return 0;
        }
    }

    /* Find empty slot */
    for (int i = 0; i < CACHE_SIZE; i++) {
        if (!bc->buffers[i].valid) {
            bc->buffers[i].block_num = block;
            memcpy(bc->buffers[i].data, data, BLOCK_SIZE);
            bc->buffers[i].valid = true;
            bc->buffers[i].dirty = true;
            bc->dirty_count++;
            return 0;
        }
    }

    return -1;  /* Cache full */
}

int cache_flush(struct buffer_cache *bc) {
    int flushed = 0;
    for (int i = 0; i < CACHE_SIZE; i++) {
        if (bc->buffers[i].valid && bc->buffers[i].dirty) {
            /* Simulate disk write */
            bc->write_count++;
            bc->buffers[i].dirty = false;
            bc->dirty_count--;
            flushed++;
        }
    }
    return flushed;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
