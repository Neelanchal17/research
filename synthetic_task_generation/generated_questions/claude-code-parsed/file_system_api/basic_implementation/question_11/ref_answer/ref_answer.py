#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 11: File Truncate Operation

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
/* Calculate blocks needed for given size */
int blocks_needed(size_t size) {
    if (size == 0) return 0;
    return (size + BLOCK_SIZE - 1) / BLOCK_SIZE;
}

/* Initialize file data structure */
void file_data_init(file_data_t *fd) {
    fd->data = NULL;
    fd->size = 0;
    fd->capacity = 0;
    fd->block_count = 0;
    for (int i = 0; i < MAX_BLOCKS; i++) {
        fd->blocks[i] = 0;
    }
}

/* Free file data structure */
void file_data_free(file_data_t *fd) {
    if (fd->data != NULL) {
        free(fd->data);
        fd->data = NULL;
    }
    fd->size = 0;
    fd->capacity = 0;
    fd->block_count = 0;
}

/* Truncate file to given length.
 * If length < size: shrinks file, frees blocks
 * If length > size: extends file, allocates blocks, fills with zeros
 * Returns 0 on success, -1 on error.
 */
int file_truncate(file_data_t *fd, size_t length) {
    int new_blocks = blocks_needed(length);

    if (new_blocks > MAX_BLOCKS) {
        return -1;  /* Too large */
    }

    size_t new_capacity = (size_t)new_blocks * BLOCK_SIZE;

    if (length == 0) {
        /* Truncate to zero */
        if (fd->data != NULL) {
            free(fd->data);
            fd->data = NULL;
        }
        fd->size = 0;
        fd->capacity = 0;
        fd->block_count = 0;
        return 0;
    }

    if (new_capacity > fd->capacity) {
        /* Need to grow */
        uint8_t *new_data = (uint8_t *)realloc(fd->data, new_capacity);
        if (new_data == NULL) {
            return -1;
        }
        /* Zero-fill new area */
        memset(new_data + fd->capacity, 0, new_capacity - fd->capacity);
        fd->data = new_data;
        fd->capacity = new_capacity;
    }

    /* If extending, zero-fill the area between old size and new size */
    if (length > fd->size) {
        memset(fd->data + fd->size, 0, length - fd->size);
    }

    fd->size = length;
    fd->block_count = new_blocks;

    /* Update block array */
    for (int i = 0; i < new_blocks; i++) {
        fd->blocks[i] = i + 1;  /* Simple sequential block allocation */
    }
    for (int i = new_blocks; i < MAX_BLOCKS; i++) {
        fd->blocks[i] = 0;
    }

    return 0;
}

/* Get current file size */
size_t file_get_size(file_data_t *fd) {
    return fd->size;
}

/* Get number of blocks used */
int file_get_block_count(file_data_t *fd) {
    return fd->block_count;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
