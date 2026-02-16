#!/usr/bin/env python3
"""
Reference answer for: Performance Optimizations Question 3: Efficient Large File Copying

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
/* Initialize stats */
void copy_stats_init(struct copy_stats *stats) {
    stats->bytes_copied = 0;
    stats->read_calls = 0;
    stats->write_calls = 0;
    stats->copy_file_range_calls = 0;
}

/* Copy using large buffer - minimizes syscalls by using 1MB buffer */
ssize_t copy_large_buffer(int src_fd, int dst_fd, size_t size, struct copy_stats *stats) {
    static char buffer[LARGE_BUFFER];
    size_t total_copied = 0;

    while (total_copied < size) {
        size_t to_read = LARGE_BUFFER;
        if (size - total_copied < to_read) {
            to_read = size - total_copied;
        }

        ssize_t bytes_read = read(src_fd, buffer, to_read);
        if (bytes_read <= 0) break;
        stats->read_calls++;

        ssize_t bytes_written = write(dst_fd, buffer, bytes_read);
        if (bytes_written <= 0) break;
        stats->write_calls++;

        total_copied += bytes_written;
        stats->bytes_copied += bytes_written;
    }

    return total_copied;
}

/* Copy using copy_file_range for zero-copy kernel-level copying */
ssize_t copy_cfr(int src_fd, int dst_fd, size_t size, struct copy_stats *stats) {
    size_t total_copied = 0;

    while (total_copied < size) {
        size_t to_copy = LARGE_BUFFER;
        if (size - total_copied < to_copy) {
            to_copy = size - total_copied;
        }

        ssize_t copied = copy_file_range(src_fd, NULL, dst_fd, NULL, to_copy, 0);
        if (copied <= 0) break;

        stats->copy_file_range_calls++;
        total_copied += copied;
        stats->bytes_copied += copied;
    }

    return total_copied;
}

/* Calculate syscalls per MB copied */
double get_syscalls_per_mb(struct copy_stats *stats) {
    if (stats->bytes_copied == 0) return 0.0;
    int total_calls = stats->read_calls + stats->write_calls + stats->copy_file_range_calls;
    double mb_copied = (double)stats->bytes_copied / (1024.0 * 1024.0);
    return (double)total_calls / mb_copied;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
