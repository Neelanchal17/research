#!/usr/bin/env python3
"""
Reference answer for: Performance Optimizations Question 1: Buffered Write Batching

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
/* Initialize buffered writer */
void bw_init(struct buffered_writer *bw, int fd) {
    bw->fd = fd;
    bw->buf_pos = 0;
    bw->write_count = 0;
    clock_gettime(CLOCK_MONOTONIC, &bw->last_flush);
}

/* Flush buffer to file */
void bw_flush(struct buffered_writer *bw) {
    if (bw->buf_pos > 0) {
        write(bw->fd, bw->buffer, bw->buf_pos);
        bw->write_count++;
        bw->buf_pos = 0;
        clock_gettime(CLOCK_MONOTONIC, &bw->last_flush);
    }
}

/* Write to buffer, flush if full */
void bw_write(struct buffered_writer *bw, const char *data, size_t len) {
    size_t offset = 0;
    while (offset < len) {
        size_t space = BUFFER_SIZE - bw->buf_pos;
        size_t to_copy = (len - offset) < space ? (len - offset) : space;
        memcpy(bw->buffer + bw->buf_pos, data + offset, to_copy);
        bw->buf_pos += to_copy;
        offset += to_copy;
        if (bw->buf_pos >= BUFFER_SIZE) {
            bw_flush(bw);
        }
    }
}

/* Check if flush needed based on timeout */
void bw_check_timeout(struct buffered_writer *bw) {
    struct timespec now;
    clock_gettime(CLOCK_MONOTONIC, &now);
    long elapsed_ms = (now.tv_sec - bw->last_flush.tv_sec) * 1000 +
                      (now.tv_nsec - bw->last_flush.tv_nsec) / 1000000;
    if (elapsed_ms >= FLUSH_TIMEOUT_MS && bw->buf_pos > 0) {
        bw_flush(bw);
    }
}

/* Get number of write() syscalls made */
int bw_get_write_count(struct buffered_writer *bw) {
    return bw->write_count;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
