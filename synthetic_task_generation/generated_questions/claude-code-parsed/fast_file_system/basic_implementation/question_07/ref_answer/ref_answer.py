#!/usr/bin/env python3
"""Reference answer for: Basic Implementation Question 7: Directory Block Allocation"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    return """
#include <string.h>

void dir_alloc_init(struct dir_allocator *da) {
    for (int i = 0; i < NUM_CG; i++) {
        da->dir_reserve[i] = DIR_BLOCK_RESERVE;
        da->data_free[i] = BLOCKS_PER_CG - DIR_BLOCK_RESERVE;
        da->dir_count[i] = 0;
    }
}

int dir_alloc_first_block(struct dir_allocator *da) {
    int best_cg = 0;
    int min_dirs = da->dir_count[0];
    for (int i = 1; i < NUM_CG; i++) {
        if (da->dir_count[i] < min_dirs && da->dir_reserve[i] > 0) {
            min_dirs = da->dir_count[i];
            best_cg = i;
        }
    }
    if (da->dir_reserve[best_cg] > 0) {
        da->dir_reserve[best_cg]--;
        da->dir_count[best_cg]++;
    }
    return best_cg;
}

int dir_alloc_extend(struct dir_allocator *da, int current_cg) {
    if (current_cg < 0 || current_cg >= NUM_CG) return -1;
    if (da->dir_reserve[current_cg] > 0) {
        da->dir_reserve[current_cg]--;
        return current_cg;
    }
    if (da->data_free[current_cg] > 0) {
        da->data_free[current_cg]--;
        return current_cg;
    }
    for (int i = 0; i < NUM_CG; i++) {
        if (da->dir_reserve[i] > 0) {
            da->dir_reserve[i]--;
            return i;
        }
    }
    return -1;
}

void dir_free_block(struct dir_allocator *da, int cg) {
    if (cg < 0 || cg >= NUM_CG) return;
    da->dir_reserve[cg]++;
}

int dir_get_count(struct dir_allocator *da, int cg) {
    if (cg < 0 || cg >= NUM_CG) return 0;
    return da->dir_count[cg];
}
"""

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
