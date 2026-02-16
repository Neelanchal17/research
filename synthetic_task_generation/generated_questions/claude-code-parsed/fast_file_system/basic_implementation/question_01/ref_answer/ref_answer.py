#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 1: Cylinder Group Structure

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void cg_init(struct cylinder_group *cg, uint32_t cg_num) {
    cg->cg_num = cg_num;
    cg->cg_start_block = cg_num * BLOCKS_PER_CG;
    memset(cg->block_bitmap, 0, sizeof(cg->block_bitmap));
    memset(cg->inode_bitmap, 0, sizeof(cg->inode_bitmap));
    cg->free_blocks = BLOCKS_PER_CG;
    cg->free_inodes = INODES_PER_CG;
    cg->num_directories = 0;
}

void ffs_init(struct ffs_superblock *sb) {
    sb->total_cgs = NUM_CYLINDER_GROUPS;
    sb->total_free_blocks = BLOCKS_PER_CG * NUM_CYLINDER_GROUPS;
    sb->total_free_inodes = INODES_PER_CG * NUM_CYLINDER_GROUPS;
    for (int i = 0; i < NUM_CYLINDER_GROUPS; i++) {
        cg_init(&sb->cg[i], i);
    }
}

int cg_alloc_block(struct cylinder_group *cg) {
    if (cg->free_blocks == 0) return -1;
    for (int i = 0; i < BLOCKS_PER_CG; i++) {
        int byte_idx = i / 8;
        int bit_idx = i % 8;
        if ((cg->block_bitmap[byte_idx] & (1 << bit_idx)) == 0) {
            cg->block_bitmap[byte_idx] |= (1 << bit_idx);
            cg->free_blocks--;
            return i;
        }
    }
    return -1;
}

int cg_alloc_inode(struct cylinder_group *cg) {
    if (cg->free_inodes == 0) return -1;
    for (int i = 0; i < INODES_PER_CG; i++) {
        int byte_idx = i / 8;
        int bit_idx = i % 8;
        if ((cg->inode_bitmap[byte_idx] & (1 << bit_idx)) == 0) {
            cg->inode_bitmap[byte_idx] |= (1 << bit_idx);
            cg->free_inodes--;
            return i;
        }
    }
    return -1;
}

void cg_free_block(struct cylinder_group *cg, int block) {
    if (block < 0 || block >= BLOCKS_PER_CG) return;
    int byte_idx = block / 8;
    int bit_idx = block % 8;
    if (cg->block_bitmap[byte_idx] & (1 << bit_idx)) {
        cg->block_bitmap[byte_idx] &= ~(1 << bit_idx);
        cg->free_blocks++;
    }
}

void cg_free_inode(struct cylinder_group *cg, int inode) {
    if (inode < 0 || inode >= INODES_PER_CG) return;
    int byte_idx = inode / 8;
    int bit_idx = inode % 8;
    if (cg->inode_bitmap[byte_idx] & (1 << bit_idx)) {
        cg->inode_bitmap[byte_idx] &= ~(1 << bit_idx);
        cg->free_inodes++;
    }
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
