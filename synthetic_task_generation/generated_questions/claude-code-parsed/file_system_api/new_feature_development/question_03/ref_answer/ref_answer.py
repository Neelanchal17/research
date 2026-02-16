#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 3: Sparse File Hole Detection

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
```c
#include <string.h>

/* Initialize sparse file with size (all holes initially) */
void sparse_init(sparse_file_t *sf, size_t size) {
    memset(sf->allocated, 0, sizeof(sf->allocated));
    sf->file_size = size;
}

/* Write data at offset, allocates blocks as needed */
int sparse_write(sparse_file_t *sf, off_t offset, size_t len) {
    if (offset < 0) return -1;

    off_t end = offset + len;
    if ((size_t)end > sf->file_size) {
        sf->file_size = end;
    }

    int start_block = offset / BLOCK_SIZE;
    int end_block = (end + BLOCK_SIZE - 1) / BLOCK_SIZE;

    for (int i = start_block; i < end_block && i < MAX_BLOCKS; i++) {
        sf->allocated[i] = true;
    }
    return 0;
}

/* Punch hole in file (deallocate blocks) */
int sparse_punch_hole(sparse_file_t *sf, off_t offset, size_t len) {
    if (offset < 0) return -1;

    off_t end = offset + len;
    int start_block = offset / BLOCK_SIZE;
    int end_block = (end + BLOCK_SIZE - 1) / BLOCK_SIZE;

    for (int i = start_block; i < end_block && i < MAX_BLOCKS; i++) {
        sf->allocated[i] = false;
    }
    return 0;
}

/* Seek to next data region at or after offset */
off_t sparse_seek_data(sparse_file_t *sf, off_t offset) {
    if (offset < 0) offset = 0;

    int block = offset / BLOCK_SIZE;
    int max_blocks = (sf->file_size + BLOCK_SIZE - 1) / BLOCK_SIZE;

    while (block < max_blocks && block < MAX_BLOCKS) {
        if (sf->allocated[block]) {
            return (off_t)block * BLOCK_SIZE;
        }
        block++;
    }
    return sf->file_size;
}

/* Seek to next hole at or after offset */
off_t sparse_seek_hole(sparse_file_t *sf, off_t offset) {
    if (offset < 0) offset = 0;

    int block = offset / BLOCK_SIZE;
    int max_blocks = (sf->file_size + BLOCK_SIZE - 1) / BLOCK_SIZE;

    while (block < max_blocks && block < MAX_BLOCKS) {
        if (!sf->allocated[block]) {
            return (off_t)block * BLOCK_SIZE;
        }
        block++;
    }
    return sf->file_size;
}

/* Check if offset is in a hole */
bool sparse_is_hole(sparse_file_t *sf, off_t offset) {
    if (offset < 0 || (size_t)offset >= sf->file_size) {
        return true;  /* Past end is considered hole */
    }
    int block = offset / BLOCK_SIZE;
    if (block >= MAX_BLOCKS) return true;
    return !sf->allocated[block];
}

/* Get actual allocated size (non-hole bytes) */
size_t sparse_allocated_size(sparse_file_t *sf) {
    int max_blocks = (sf->file_size + BLOCK_SIZE - 1) / BLOCK_SIZE;
    size_t count = 0;

    for (int i = 0; i < max_blocks && i < MAX_BLOCKS; i++) {
        if (sf->allocated[i]) {
            count += BLOCK_SIZE;
        }
    }
    return count;
}
```
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
