#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 2: Block Group Selection

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void alloc_init(struct ffs_allocator *fa) {
    for (int i = 0; i < NUM_CG; i++) {
        fa->cg[i].free_blocks = BLOCKS_PER_CG;
        fa->cg[i].free_inodes = 64;
        fa->cg[i].num_directories = 0;
    }
}

int select_cg_for_file(struct ffs_allocator *fa, int parent_cg) {
    // Prefer parent's CG if it has free blocks
    if (parent_cg >= 0 && parent_cg < NUM_CG && fa->cg[parent_cg].free_blocks > 0) {
        return parent_cg;
    }
    // Fallback: find any CG with free blocks
    for (int i = 0; i < NUM_CG; i++) {
        if (fa->cg[i].free_blocks > 0) {
            return i;
        }
    }
    return -1;
}

int select_cg_for_directory(struct ffs_allocator *fa, int parent_cg) {
    // Find CG with fewest directories and adequate free space
    int best_cg = -1;
    int min_dirs = 0x7FFFFFFF;
    for (int i = 0; i < NUM_CG; i++) {
        if (fa->cg[i].free_blocks > 0 && fa->cg[i].num_directories < min_dirs) {
            min_dirs = fa->cg[i].num_directories;
            best_cg = i;
        }
    }
    return best_cg;
}

void update_cg_stats(struct ffs_allocator *fa, int cg, int blocks_used, int is_dir) {
    if (cg < 0 || cg >= NUM_CG) return;
    fa->cg[cg].free_blocks -= blocks_used;
    if (is_dir) {
        fa->cg[cg].num_directories++;
    }
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
