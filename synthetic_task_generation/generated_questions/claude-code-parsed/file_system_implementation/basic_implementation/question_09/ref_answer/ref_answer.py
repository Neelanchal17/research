#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 9: File System Superblock Management

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void sb_init(struct superblock *sb, uint32_t total_blocks, uint32_t inode_count, uint32_t block_size) {
    memset(sb, 0, sizeof(struct superblock));
    sb->magic = MAGIC_NUMBER;
    sb->block_size = block_size;
    sb->total_blocks = total_blocks;
    sb->inode_count = inode_count;
    sb->free_blocks = total_blocks;
    sb->free_inodes = inode_count;
    sb->first_data_block = 1;  /* After superblock */
    sb->version = 1;
    sb->mounted = false;
}

bool sb_validate(struct superblock *sb) {
    if (sb->magic != MAGIC_NUMBER) return false;
    if (sb->block_size == 0) return false;
    if (sb->total_blocks == 0) return false;
    return true;
}

void sb_mount(struct superblock *sb) {
    sb->mounted = true;
}

void sb_unmount(struct superblock *sb) {
    sb->mounted = false;
}

void sb_update_free_blocks(struct superblock *sb, int delta) {
    int new_val = (int)sb->free_blocks + delta;
    if (new_val < 0) new_val = 0;
    if (new_val > (int)sb->total_blocks) new_val = sb->total_blocks;
    sb->free_blocks = new_val;
}

void sb_update_free_inodes(struct superblock *sb, int delta) {
    int new_val = (int)sb->free_inodes + delta;
    if (new_val < 0) new_val = 0;
    if (new_val > (int)sb->inode_count) new_val = sb->inode_count;
    sb->free_inodes = new_val;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
