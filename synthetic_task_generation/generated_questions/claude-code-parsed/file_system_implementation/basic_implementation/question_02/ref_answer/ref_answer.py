#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 2: Superblock Management

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void superblock_init(struct superblock* sb, uint32_t total_blocks, uint32_t inode_blocks) {
    sb->magic = MAGIC_NUMBER;
    sb->block_size = BLOCK_SIZE;
    sb->total_blocks = total_blocks;
    sb->inode_blocks = inode_blocks;
    // 1 block for superblock + inode_blocks for inodes
    sb->data_blocks = total_blocks - 1 - inode_blocks;
    sb->free_blocks = sb->data_blocks;
    sb->free_inodes = inode_blocks * (BLOCK_SIZE / sizeof(struct superblock));
    sb->root_inode = 0;
}

bool superblock_is_valid(struct superblock* sb) {
    return sb->magic == MAGIC_NUMBER;
}

void superblock_update_free_blocks(struct superblock* sb, int delta) {
    sb->free_blocks += delta;
}

uint32_t superblock_get_data_blocks(struct superblock* sb) {
    return sb->data_blocks;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
