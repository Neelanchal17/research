#!/usr/bin/env python3
"""
Reference answer for: Performance Optimizations Question 4: Read-Ahead Buffering

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
/* Initialize buffered reader */
void br_init(struct buffered_reader *br, int fd) {
    br->fd = fd;
    br->buf_pos = 0;
    br->buf_valid = 0;
    br->read_count = 0;
}

/* Read with read-ahead buffering to reduce syscalls */
ssize_t br_read(struct buffered_reader *br, void *buf, size_t count) {
    size_t total_read = 0;
    char *out = (char *)buf;

    while (total_read < count) {
        /* If buffer is empty, fill it */
        if (br->buf_pos >= br->buf_valid) {
            ssize_t bytes_read = read(br->fd, br->buffer, READAHEAD_SIZE);
            if (bytes_read <= 0) {
                /* EOF or error */
                if (total_read > 0) return total_read;
                return bytes_read;
            }
            br->read_count++;
            br->buf_pos = 0;
            br->buf_valid = bytes_read;
        }

        /* Copy from buffer to output */
        size_t available = br->buf_valid - br->buf_pos;
        size_t to_copy = count - total_read;
        if (to_copy > available) {
            to_copy = available;
        }

        memcpy(out + total_read, br->buffer + br->buf_pos, to_copy);
        br->buf_pos += to_copy;
        total_read += to_copy;
    }

    return total_read;
}

/* Get number of read() syscalls made */
int br_get_read_count(struct buffered_reader *br) {
    return br->read_count;
}

/* Reset the buffered reader */
void br_reset(struct buffered_reader *br) {
    br->buf_pos = 0;
    br->buf_valid = 0;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
