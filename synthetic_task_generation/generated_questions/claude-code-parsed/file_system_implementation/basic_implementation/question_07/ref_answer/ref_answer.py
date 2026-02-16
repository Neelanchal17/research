#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 7: Data Block Allocation with Free List

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void block_alloc_init(struct block_allocator *ba) {
    ba->free_list_head = 0;
    ba->free_count = TOTAL_BLOCKS;

    for (int i = 0; i < TOTAL_BLOCKS; i++) {
        ba->next_block[i] = i + 1;
        ba->allocated[i] = false;
    }
    ba->next_block[TOTAL_BLOCKS - 1] = -1;
}

int block_alloc(struct block_allocator *ba) {
    if (ba->free_list_head < 0) return -1;

    int block = ba->free_list_head;
    ba->free_list_head = ba->next_block[block];
    ba->allocated[block] = true;
    ba->free_count--;

    return block;
}

void block_free(struct block_allocator *ba, int block_num) {
    if (block_num < 0 || block_num >= TOTAL_BLOCKS) return;
    if (!ba->allocated[block_num]) return;

    ba->allocated[block_num] = false;
    ba->next_block[block_num] = ba->free_list_head;
    ba->free_list_head = block_num;
    ba->free_count++;
}

bool block_is_allocated(struct block_allocator *ba, int block_num) {
    if (block_num < 0 || block_num >= TOTAL_BLOCKS) return false;
    return ba->allocated[block_num];
}

int block_free_count(struct block_allocator *ba) {
    return ba->free_count;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
