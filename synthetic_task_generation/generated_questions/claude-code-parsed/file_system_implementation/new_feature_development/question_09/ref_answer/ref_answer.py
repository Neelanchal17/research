#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 9: File Hole Support (Sparse Files)

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void sparse_init(struct sparse_file *sf) {
    sf->extent_count = 0;
    sf->file_size = 0;
    sf->blocks_allocated = 0;
    for (int i = 0; i < 16; i++) {
        sf->extents[i].valid = false;
    }
}

int sparse_write(struct sparse_file *sf, uint32_t offset, uint32_t length, uint32_t phys_block) {
    uint32_t start_block = offset / BLOCK_SIZE;

    /* Find or create extent */
    for (int i = 0; i < 16; i++) {
        if (!sf->extents[i].valid) {
            sf->extents[i].logical_start = start_block;
            sf->extents[i].physical_block = phys_block;
            sf->extents[i].length = length;
            sf->extents[i].valid = true;
            sf->extent_count++;
            sf->blocks_allocated += length;
            if (offset + length * BLOCK_SIZE > sf->file_size) {
                sf->file_size = offset + length * BLOCK_SIZE;
            }
            return 0;
        }
    }
    return -1;
}

bool sparse_is_hole(struct sparse_file *sf, uint32_t block) {
    for (int i = 0; i < 16; i++) {
        if (sf->extents[i].valid) {
            uint32_t start = sf->extents[i].logical_start;
            uint32_t end = start + sf->extents[i].length;
            if (block >= start && block < end) {
                return false;  /* Block is allocated */
            }
        }
    }
    return true;  /* Block is a hole */
}

int sparse_punch_hole(struct sparse_file *sf, uint32_t start_block, uint32_t count) {
    for (int i = 0; i < 16; i++) {
        if (sf->extents[i].valid) {
            uint32_t ext_start = sf->extents[i].logical_start;
            uint32_t ext_end = ext_start + sf->extents[i].length;

            /* Check for overlap */
            if (start_block < ext_end && start_block + count > ext_start) {
                /* Simple case: invalidate if fully covered */
                if (start_block <= ext_start && start_block + count >= ext_end) {
                    sf->blocks_allocated -= sf->extents[i].length;
                    sf->extents[i].valid = false;
                    sf->extent_count--;
                } else if (start_block > ext_start) {
                    /* Punch in middle or end - shrink extent */
                    uint32_t removed = ext_end - start_block;
                    if (removed > count) removed = count;
                    sf->extents[i].length = start_block - ext_start;
                    sf->blocks_allocated -= removed;
                }
            }
        }
    }
    return 0;
}

uint32_t sparse_get_allocated(struct sparse_file *sf) {
    return sf->blocks_allocated;
}

int sparse_lookup(struct sparse_file *sf, uint32_t logical_block) {
    for (int i = 0; i < 16; i++) {
        if (sf->extents[i].valid) {
            uint32_t start = sf->extents[i].logical_start;
            uint32_t end = start + sf->extents[i].length;
            if (logical_block >= start && logical_block < end) {
                return sf->extents[i].physical_block + (logical_block - start);
            }
        }
    }
    return -1;  /* Hole */
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
