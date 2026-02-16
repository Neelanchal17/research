#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 8: Indirect Block Pointer Management

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void inode_init(struct inode *inode) {
    memset(inode, 0, sizeof(struct inode));
}

int get_block_ptr(struct inode *inode, struct block_map *map, int logical_block) {
    if (logical_block < 0) return -1;

    /* Direct blocks */
    if (logical_block < DIRECT_BLOCKS) {
        return inode->direct[logical_block];
    }

    /* Single indirect */
    int indirect_idx = logical_block - DIRECT_BLOCKS;
    if (indirect_idx < PTRS_PER_BLOCK) {
        if (inode->indirect == 0) return 0;
        return map->indirect_block[indirect_idx];
    }

    /* Double indirect */
    int double_idx = indirect_idx - PTRS_PER_BLOCK;
    if (double_idx < PTRS_PER_BLOCK * PTRS_PER_BLOCK) {
        if (inode->double_indirect == 0) return 0;
        int first_level = double_idx / PTRS_PER_BLOCK;
        int second_level = double_idx % PTRS_PER_BLOCK;
        return map->second_level[first_level][second_level];
    }

    return -1;  /* Beyond max file size */
}

int set_block_ptr(struct inode *inode, struct block_map *map, int logical_block, uint32_t physical_block) {
    if (logical_block < 0) return -1;

    /* Direct blocks */
    if (logical_block < DIRECT_BLOCKS) {
        inode->direct[logical_block] = physical_block;
        return 0;
    }

    /* Single indirect */
    int indirect_idx = logical_block - DIRECT_BLOCKS;
    if (indirect_idx < PTRS_PER_BLOCK) {
        map->indirect_block[indirect_idx] = physical_block;
        return 0;
    }

    /* Double indirect */
    int double_idx = indirect_idx - PTRS_PER_BLOCK;
    if (double_idx < PTRS_PER_BLOCK * PTRS_PER_BLOCK) {
        int first_level = double_idx / PTRS_PER_BLOCK;
        int second_level = double_idx % PTRS_PER_BLOCK;
        map->second_level[first_level][second_level] = physical_block;
        return 0;
    }

    return -1;
}

int max_file_blocks(void) {
    return DIRECT_BLOCKS + PTRS_PER_BLOCK + PTRS_PER_BLOCK * PTRS_PER_BLOCK;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
