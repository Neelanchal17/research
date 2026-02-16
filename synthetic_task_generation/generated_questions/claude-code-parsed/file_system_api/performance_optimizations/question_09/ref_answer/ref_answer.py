#!/usr/bin/env python3
"""
Reference answer for: Performance Optimizations Question 9: Seek Pattern Optimization

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void sched_init(struct read_scheduler *sched) {
    sched->count = 0;
    sched->seeks_performed = 0;
    sched->bytes_read = 0;
}

int sched_add_read(struct read_scheduler *sched, uint64_t offset, size_t size, void *buf) {
    if (sched->count >= MAX_REQUESTS) {
        return -1;
    }
    sched->requests[sched->count].offset = offset;
    sched->requests[sched->count].size = size;
    sched->requests[sched->count].buffer = buf;
    sched->requests[sched->count].completed = 0;
    sched->count++;
    return 0;
}

/* Sort requests by offset for optimal seek pattern */
static void sort_requests(struct read_scheduler *sched) {
    for (int i = 0; i < sched->count - 1; i++) {
        for (int j = 0; j < sched->count - i - 1; j++) {
            if (sched->requests[j].offset > sched->requests[j+1].offset) {
                struct read_request tmp = sched->requests[j];
                sched->requests[j] = sched->requests[j+1];
                sched->requests[j+1] = tmp;
            }
        }
    }
}

int sched_execute(struct read_scheduler *sched, int fd) {
    if (sched->count == 0) {
        return 0;
    }

    /* Sort requests by offset to minimize seeks */
    sort_requests(sched);

    sched->seeks_performed = 0;
    sched->bytes_read = 0;

    /* Execute reads in sorted order, coalescing adjacent requests */
    int i = 0;
    while (i < sched->count) {
        uint64_t start_offset = sched->requests[i].offset;
        size_t total_size = sched->requests[i].size;
        int coalesced = 1;

        /* Check for adjacent requests that can be coalesced */
        while (i + coalesced < sched->count) {
            uint64_t next_offset = sched->requests[i + coalesced].offset;
            if (next_offset == start_offset + total_size) {
                total_size += sched->requests[i + coalesced].size;
                coalesced++;
            } else {
                break;
            }
        }

        /* Execute read for this group */
        sched->seeks_performed++;

        /* Read each request individually but count as one seek */
        for (int j = 0; j < coalesced; j++) {
            mock_pread(fd, sched->requests[i + j].buffer,
                      sched->requests[i + j].size,
                      sched->requests[i + j].offset);
            sched->requests[i + j].completed = 1;
            sched->bytes_read += sched->requests[i + j].size;
        }

        i += coalesced;
    }

    return sched->count;
}

int sched_get_seeks(struct read_scheduler *sched) {
    return sched->seeks_performed;
}

float sched_efficiency(struct read_scheduler *sched) {
    if (sched->seeks_performed == 0) {
        return 0.0f;
    }
    return (float)sched->bytes_read / (float)sched->seeks_performed;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
