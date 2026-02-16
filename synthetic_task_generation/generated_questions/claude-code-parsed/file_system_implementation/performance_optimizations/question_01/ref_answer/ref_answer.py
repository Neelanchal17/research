#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 1: Bitmap Allocation Optimization

This file contains the reference implementation that passes all tests.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void fast_alloc_init(struct fast_allocator* fa) {
    memset(fa->bitmap, 0, TOTAL_BLOCKS / BITS_PER_BYTE);
    fa->free_count = TOTAL_BLOCKS;
    fa->last_alloc = 0;
}

int fast_block_alloc(struct fast_allocator* fa) {
    if (fa->free_count == 0) return -1;

    /* Start search from last allocation point for locality */
    int start = fa->last_alloc;
    for (int i = 0; i < TOTAL_BLOCKS; i++) {
        int block = (start + i) % TOTAL_BLOCKS;
        int byte_idx = block / BITS_PER_BYTE;
        int bit_idx = block % BITS_PER_BYTE;

        if (!(fa->bitmap[byte_idx] & (1 << bit_idx))) {
            /* Block is free, allocate it */
            fa->bitmap[byte_idx] |= (1 << bit_idx);
            fa->free_count--;
            fa->last_alloc = block;
            return block;
        }
    }
    return -1;
}

void fast_block_free(struct fast_allocator* fa, int block_num) {
    if (block_num < 0 || block_num >= TOTAL_BLOCKS) return;

    int byte_idx = block_num / BITS_PER_BYTE;
    int bit_idx = block_num % BITS_PER_BYTE;

    if (fa->bitmap[byte_idx] & (1 << bit_idx)) {
        fa->bitmap[byte_idx] &= ~(1 << bit_idx);
        fa->free_count++;
        /* Update hint for quick reallocation */
        fa->last_alloc = block_num;
    }
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
