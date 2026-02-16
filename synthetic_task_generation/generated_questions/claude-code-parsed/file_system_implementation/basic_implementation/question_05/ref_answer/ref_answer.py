#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 5: Inode Structure Management

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void inode_init_file(struct inode* inode) {
    memset(inode, 0, sizeof(struct inode));
    inode->mode = S_IFREG;
    inode->nlink = 1;
}

void inode_init_dir(struct inode* inode) {
    memset(inode, 0, sizeof(struct inode));
    inode->mode = S_IFDIR;
    inode->nlink = 2;  // . and parent link
}

int inode_add_block(struct inode* inode, uint32_t block_num) {
    if (inode->blocks >= DIRECT_BLOCKS) return -1;
    int slot = inode->blocks;
    inode->direct[slot] = block_num;
    inode->blocks++;
    return slot;
}

uint32_t inode_get_block(struct inode* inode, uint32_t offset) {
    uint32_t block_idx = offset / BLOCK_SIZE;
    if (block_idx >= inode->blocks) return 0;
    if (block_idx < DIRECT_BLOCKS) {
        return inode->direct[block_idx];
    }
    return 0;
}

void inode_link(struct inode* inode) {
    inode->nlink++;
}

bool inode_unlink(struct inode* inode) {
    if (inode->nlink > 0) {
        inode->nlink--;
    }
    return inode->nlink == 0;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
