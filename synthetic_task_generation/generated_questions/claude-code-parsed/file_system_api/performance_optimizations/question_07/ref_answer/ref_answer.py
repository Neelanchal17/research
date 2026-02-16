#!/usr/bin/env python3
"""
Reference answer for: Performance Optimizations Question 7: File Descriptor Pooling

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void fdp_init(struct fd_pool *pool) {
    memset(pool, 0, sizeof(*pool));
    pool->count = 0;
    pool->opens = 0;
    pool->closes = 0;
    pool->hits = 0;
}

int fdp_open(struct fd_pool *pool, const char *path, int flags) {
    /* Check if we have this file in the pool */
    for (int i = 0; i < pool->count; i++) {
        if (pool->entries[i].valid && strcmp(pool->entries[i].path, path) == 0) {
            pool->entries[i].ref_count++;
            pool->hits++;
            return pool->entries[i].fd;
        }
    }

    /* Not in pool, need to open */
    pool->opens++;
    int fd = open(path, flags);
    if (fd < 0) return fd;

    /* Add to pool if space available */
    if (pool->count < MAX_POOL_SIZE) {
        strncpy(pool->entries[pool->count].path, path, 255);
        pool->entries[pool->count].path[255] = '\\0';
        pool->entries[pool->count].fd = fd;
        pool->entries[pool->count].ref_count = 1;
        pool->entries[pool->count].valid = 1;
        pool->count++;
    }

    return fd;
}

void fdp_close(struct fd_pool *pool, int fd) {
    /* Find entry and decrement ref count */
    for (int i = 0; i < pool->count; i++) {
        if (pool->entries[i].valid && pool->entries[i].fd == fd) {
            pool->entries[i].ref_count--;
            /* Keep in pool even if ref_count is 0 for reuse */
            return;
        }
    }
    /* Not in pool, do real close */
    pool->closes++;
    close(fd);
}

int fdp_get_open_count(struct fd_pool *pool) {
    int count = 0;
    for (int i = 0; i < pool->count; i++) {
        if (pool->entries[i].valid && pool->entries[i].ref_count > 0) {
            count++;
        }
    }
    return count;
}

float fdp_hit_rate(struct fd_pool *pool) {
    int total = pool->opens + pool->hits;
    if (total == 0) return 0.0f;
    return (float)pool->hits / (float)total;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
