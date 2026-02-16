#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 1: Inode Bitmap Allocation

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void inode_bitmap_init(struct inode_bitmap* ib) {
    memset(ib->bitmap, 0, sizeof(ib->bitmap));
    ib->free_count = TOTAL_INODES;
}

int inode_alloc(struct inode_bitmap* ib) {
    for (int i = 0; i < TOTAL_INODES; i++) {
        int byte_idx = i / BITS_PER_BYTE;
        int bit_idx = i % BITS_PER_BYTE;
        if (!(ib->bitmap[byte_idx] & (1 << bit_idx))) {
            ib->bitmap[byte_idx] |= (1 << bit_idx);
            ib->free_count--;
            return i;
        }
    }
    return -1;
}

void inode_free(struct inode_bitmap* ib, int inode_num) {
    if (inode_num < 0 || inode_num >= TOTAL_INODES) return;
    int byte_idx = inode_num / BITS_PER_BYTE;
    int bit_idx = inode_num % BITS_PER_BYTE;
    if (ib->bitmap[byte_idx] & (1 << bit_idx)) {
        ib->bitmap[byte_idx] &= ~(1 << bit_idx);
        ib->free_count++;
    }
}

bool inode_is_allocated(struct inode_bitmap* ib, int inode_num) {
    if (inode_num < 0 || inode_num >= TOTAL_INODES) return false;
    int byte_idx = inode_num / BITS_PER_BYTE;
    int bit_idx = inode_num % BITS_PER_BYTE;
    return (ib->bitmap[byte_idx] & (1 << bit_idx)) != 0;
}

int inode_get_free_count(struct inode_bitmap* ib) {
    return ib->free_count;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
