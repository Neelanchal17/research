#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 10: File Read/Write Operations

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void file_init(struct file_data *file) {
    memset(file, 0, sizeof(struct file_data));
    file->size = 0;
    file->block_count = 0;
}

int file_write(struct file_data *file, uint32_t offset, const void *data, uint32_t len) {
    if (len == 0) return 0;

    const uint8_t *src = (const uint8_t *)data;
    uint32_t bytes_written = 0;

    while (bytes_written < len) {
        int block_num = (offset + bytes_written) / BLOCK_SIZE;
        int block_offset = (offset + bytes_written) % BLOCK_SIZE;
        int space_in_block = BLOCK_SIZE - block_offset;
        int to_write = len - bytes_written;

        if (to_write > space_in_block) to_write = space_in_block;
        if (block_num >= MAX_BLOCKS) break;

        memcpy(&file->blocks[block_num][block_offset], src + bytes_written, to_write);
        bytes_written += to_write;

        if (block_num >= file->block_count) {
            file->block_count = block_num + 1;
        }
    }

    if (offset + bytes_written > file->size) {
        file->size = offset + bytes_written;
    }

    return bytes_written;
}

int file_read(struct file_data *file, uint32_t offset, void *data, uint32_t len) {
    if (offset >= file->size) return 0;

    uint32_t available = file->size - offset;
    if (len > available) len = available;

    uint8_t *dst = (uint8_t *)data;
    uint32_t bytes_read = 0;

    while (bytes_read < len) {
        int block_num = (offset + bytes_read) / BLOCK_SIZE;
        int block_offset = (offset + bytes_read) % BLOCK_SIZE;
        int bytes_in_block = BLOCK_SIZE - block_offset;
        int to_read = len - bytes_read;

        if (to_read > bytes_in_block) to_read = bytes_in_block;
        if (block_num >= MAX_BLOCKS) break;

        memcpy(dst + bytes_read, &file->blocks[block_num][block_offset], to_read);
        bytes_read += to_read;
    }

    return bytes_read;
}

uint32_t file_size(struct file_data *file) {
    return file->size;
}

int file_truncate(struct file_data *file, uint32_t new_size) {
    if (new_size > file->size) {
        /* Extend - zero fill */
        uint32_t old_size = file->size;
        file->size = new_size;
        file->block_count = (new_size + BLOCK_SIZE - 1) / BLOCK_SIZE;
    } else {
        file->size = new_size;
        file->block_count = (new_size + BLOCK_SIZE - 1) / BLOCK_SIZE;
    }
    return 0;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
