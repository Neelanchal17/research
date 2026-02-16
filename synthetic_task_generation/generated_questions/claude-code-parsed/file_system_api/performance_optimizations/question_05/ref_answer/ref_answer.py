#!/usr/bin/env python3
"""
Reference answer for: Performance Optimizations Question 5: Directory Listing Cache

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void dc_init(struct dir_cache *dc) {
    memset(dc, 0, sizeof(*dc));
    dc->path[0] = '\\0';
    dc->entry_count = 0;
    dc->cache_time_ms = 0;
    dc->hits = 0;
    dc->misses = 0;
}

int dc_list(struct dir_cache *dc, const char *path, struct dir_entry **entries) {
    uint64_t now = get_time_ms();

    /* Check if cached and not expired */
    if (dc->entry_count > 0 && strcmp(dc->path, path) == 0 &&
        (now - dc->cache_time_ms) < CACHE_TTL_MS) {
        dc->hits++;
        *entries = dc->entries;
        return dc->entry_count;
    }

    /* Cache miss - need to read directory */
    dc->misses++;
    strncpy(dc->path, path, sizeof(dc->path) - 1);
    dc->path[sizeof(dc->path) - 1] = '\\0';
    dc->entry_count = mock_readdir(path, dc->entries, MAX_ENTRIES);
    dc->cache_time_ms = now;
    *entries = dc->entries;
    return dc->entry_count;
}

void dc_invalidate(struct dir_cache *dc, const char *path) {
    if (strcmp(dc->path, path) == 0) {
        dc->entry_count = 0;
        dc->path[0] = '\\0';
    }
}

float dc_hit_rate(struct dir_cache *dc) {
    int total = dc->hits + dc->misses;
    if (total == 0) return 0.0f;
    return (float)dc->hits / (float)total;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
