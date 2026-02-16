#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Basic Implementation - Question 04
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void gc_selector_init(GreedyGCSelector *gc, int num_blocks, int pages_per_block) {
    gc->num_blocks = num_blocks;
    gc->pages_per_block = pages_per_block;
    gc->valid_counts = (int *)malloc(num_blocks * sizeof(int));
    for (int i = 0; i < num_blocks; i++) {
        gc->valid_counts[i] = 0;
    }
}

void gc_selector_update_valid_count(GreedyGCSelector *gc, int block, int valid_pages) {
    if (block >= 0 && block < gc->num_blocks) {
        gc->valid_counts[block] = valid_pages;
    }
}

void gc_selector_increment_valid(GreedyGCSelector *gc, int block) {
    if (block >= 0 && block < gc->num_blocks) {
        gc->valid_counts[block]++;
    }
}

void gc_selector_decrement_valid(GreedyGCSelector *gc, int block) {
    if (block >= 0 && block < gc->num_blocks && gc->valid_counts[block] > 0) {
        gc->valid_counts[block]--;
    }
}

static bool is_excluded(int block, int *exclude_blocks, int exclude_count) {
    for (int i = 0; i < exclude_count; i++) {
        if (exclude_blocks[i] == block) {
            return true;
        }
    }
    return false;
}

int gc_selector_select_victim(GreedyGCSelector *gc, int *exclude_blocks, int exclude_count) {
    int victim = -1;
    int min_valid = gc->pages_per_block + 1;

    for (int i = 0; i < gc->num_blocks; i++) {
        if (exclude_blocks && is_excluded(i, exclude_blocks, exclude_count)) {
            continue;
        }
        if (gc->valid_counts[i] < min_valid) {
            min_valid = gc->valid_counts[i];
            victim = i;
        }
    }
    return victim;
}

int gc_selector_get_reclaimable_pages(GreedyGCSelector *gc, int block) {
    if (block < 0 || block >= gc->num_blocks) {
        return 0;
    }
    return gc->pages_per_block - gc->valid_counts[block];
}

void gc_selector_destroy(GreedyGCSelector *gc) {
    if (gc->valid_counts) {
        free(gc->valid_counts);
    }
}
'''

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
