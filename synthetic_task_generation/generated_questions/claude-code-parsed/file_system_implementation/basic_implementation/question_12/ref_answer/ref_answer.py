#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 12: File System Link Operations

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void link_table_init(struct link_table *lt) {
    memset(lt, 0, sizeof(struct link_table));
    lt->allocated_count = 0;
}

int link_create_inode(struct link_table *lt) {
    for (int i = 0; i < MAX_INODES; i++) {
        if (!lt->inodes[i].allocated) {
            lt->inodes[i].allocated = true;
            lt->inodes[i].link_count = 1;
            lt->inodes[i].size = 0;
            lt->inodes[i].data_block = -1;
            lt->allocated_count++;
            return i;
        }
    }
    return -1;
}

int link_add(struct link_table *lt, int inode) {
    if (inode < 0 || inode >= MAX_INODES) return -1;
    if (!lt->inodes[inode].allocated) return -1;

    lt->inodes[inode].link_count++;
    return lt->inodes[inode].link_count;
}

int link_remove(struct link_table *lt, int inode) {
    if (inode < 0 || inode >= MAX_INODES) return -1;
    if (!lt->inodes[inode].allocated) return -1;
    if (lt->inodes[inode].link_count <= 0) return -1;

    lt->inodes[inode].link_count--;
    return lt->inodes[inode].link_count;
}

int link_count(struct link_table *lt, int inode) {
    if (inode < 0 || inode >= MAX_INODES) return -1;
    if (!lt->inodes[inode].allocated) return -1;
    return lt->inodes[inode].link_count;
}

bool link_should_delete(struct link_table *lt, int inode) {
    if (inode < 0 || inode >= MAX_INODES) return false;
    if (!lt->inodes[inode].allocated) return false;
    return lt->inodes[inode].link_count == 0;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
