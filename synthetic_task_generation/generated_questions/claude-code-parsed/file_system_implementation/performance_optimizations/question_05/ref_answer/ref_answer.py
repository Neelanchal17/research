#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 5: Block Group Locality

This file contains the reference implementation that passes all tests.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void group_alloc_init(struct group_allocator *ga) {
    ga->total_free = TOTAL_BLOCKS;
    for (int g = 0; g < NUM_GROUPS; g++) {
        ga->groups[g].free_count = BLOCKS_PER_GROUP;
        memset(ga->groups[g].bitmap, 0, BLOCKS_PER_GROUP / 8);
    }
}

int group_alloc_block(struct group_allocator *ga, int preferred_group) {
    if (ga->total_free == 0) return -1;

    /* Try preferred group first */
    if (preferred_group >= 0 && preferred_group < NUM_GROUPS) {
        struct block_group *bg = &ga->groups[preferred_group];
        if (bg->free_count > 0) {
            for (int i = 0; i < BLOCKS_PER_GROUP; i++) {
                int byte_idx = i / 8;
                int bit_idx = i % 8;
                if (!(bg->bitmap[byte_idx] & (1 << bit_idx))) {
                    bg->bitmap[byte_idx] |= (1 << bit_idx);
                    bg->free_count--;
                    ga->total_free--;
                    return preferred_group * BLOCKS_PER_GROUP + i;
                }
            }
        }
    }

    /* Fallback: search other groups */
    for (int g = 0; g < NUM_GROUPS; g++) {
        struct block_group *bg = &ga->groups[g];
        if (bg->free_count > 0) {
            for (int i = 0; i < BLOCKS_PER_GROUP; i++) {
                int byte_idx = i / 8;
                int bit_idx = i % 8;
                if (!(bg->bitmap[byte_idx] & (1 << bit_idx))) {
                    bg->bitmap[byte_idx] |= (1 << bit_idx);
                    bg->free_count--;
                    ga->total_free--;
                    return g * BLOCKS_PER_GROUP + i;
                }
            }
        }
    }

    return -1;
}

void group_free_block(struct group_allocator *ga, int block_num) {
    if (block_num < 0 || block_num >= TOTAL_BLOCKS) return;

    int group = block_num / BLOCKS_PER_GROUP;
    int offset = block_num % BLOCKS_PER_GROUP;
    int byte_idx = offset / 8;
    int bit_idx = offset % 8;

    struct block_group *bg = &ga->groups[group];
    if (bg->bitmap[byte_idx] & (1 << bit_idx)) {
        bg->bitmap[byte_idx] &= ~(1 << bit_idx);
        bg->free_count++;
        ga->total_free++;
    }
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
