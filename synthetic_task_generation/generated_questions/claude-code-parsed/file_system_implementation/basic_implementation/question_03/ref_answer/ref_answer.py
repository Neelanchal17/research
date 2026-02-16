#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 3: Data Block Allocation

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void block_alloc_init(struct block_allocator* ba, int reserved_blocks) {
    memset(ba->bitmap, 0, sizeof(ba->bitmap));
    ba->first_data_block = reserved_blocks;
    ba->free_count = TOTAL_BLOCKS - reserved_blocks;
    // Mark reserved blocks as allocated
    for (int i = 0; i < reserved_blocks; i++) {
        int byte_idx = i / BITS_PER_BYTE;
        int bit_idx = i % BITS_PER_BYTE;
        ba->bitmap[byte_idx] |= (1 << bit_idx);
    }
}

int block_alloc(struct block_allocator* ba) {
    for (int i = ba->first_data_block; i < TOTAL_BLOCKS; i++) {
        int byte_idx = i / BITS_PER_BYTE;
        int bit_idx = i % BITS_PER_BYTE;
        if (!(ba->bitmap[byte_idx] & (1 << bit_idx))) {
            ba->bitmap[byte_idx] |= (1 << bit_idx);
            ba->free_count--;
            return i;
        }
    }
    return -1;
}

void block_free(struct block_allocator* ba, int block_num) {
    if (block_num < ba->first_data_block || block_num >= TOTAL_BLOCKS) return;
    int byte_idx = block_num / BITS_PER_BYTE;
    int bit_idx = block_num % BITS_PER_BYTE;
    if (ba->bitmap[byte_idx] & (1 << bit_idx)) {
        ba->bitmap[byte_idx] &= ~(1 << bit_idx);
        ba->free_count++;
    }
}

int block_alloc_contiguous(struct block_allocator* ba, int n) {
    for (int start = ba->first_data_block; start <= TOTAL_BLOCKS - n; start++) {
        bool found = true;
        for (int j = 0; j < n; j++) {
            int byte_idx = (start + j) / BITS_PER_BYTE;
            int bit_idx = (start + j) % BITS_PER_BYTE;
            if (ba->bitmap[byte_idx] & (1 << bit_idx)) {
                found = false;
                break;
            }
        }
        if (found) {
            for (int j = 0; j < n; j++) {
                int byte_idx = (start + j) / BITS_PER_BYTE;
                int bit_idx = (start + j) % BITS_PER_BYTE;
                ba->bitmap[byte_idx] |= (1 << bit_idx);
            }
            ba->free_count -= n;
            return start;
        }
    }
    return -1;
}

bool block_is_allocated(struct block_allocator* ba, int block_num) {
    if (block_num < 0 || block_num >= TOTAL_BLOCKS) return false;
    int byte_idx = block_num / BITS_PER_BYTE;
    int bit_idx = block_num % BITS_PER_BYTE;
    return (ba->bitmap[byte_idx] & (1 << bit_idx)) != 0;
}

int block_get_free_count(struct block_allocator* ba) {
    return ba->free_count;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
