#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 10: Read-Ahead for Sequential Access

This file contains the reference implementation that passes all tests.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void ra_init(struct readahead *ra) {
    memset(ra->cache, -1, sizeof(ra->cache));
    memset(ra->cache_valid, 0, sizeof(ra->cache_valid));
    ra->last_block = -1;
    ra->sequential_count = 0;
    ra->ra_window = 1;
    ra->prefetch_hits = 0;
    ra->total_reads = 0;
}

static int ra_in_cache(struct readahead *ra, int block) {
    int slot = block % CACHE_SIZE;
    return ra->cache_valid[slot] && ra->cache[slot] == block;
}

static void ra_add_to_cache(struct readahead *ra, int block) {
    int slot = block % CACHE_SIZE;
    ra->cache[slot] = block;
    ra->cache_valid[slot] = 1;
}

static void ra_prefetch(struct readahead *ra, int start, int count) {
    for (int i = 0; i < count && i < READAHEAD_MAX; i++) {
        ra_add_to_cache(ra, start + i);
    }
}

int ra_read(struct readahead *ra, int block) {
    ra->total_reads++;

    /* Check if block is in cache */
    if (ra_in_cache(ra, block)) {
        ra->prefetch_hits++;
    }

    /* Detect sequential access */
    if (ra->last_block >= 0 && block == ra->last_block + 1) {
        ra->sequential_count++;
        /* Increase read-ahead window for sequential access */
        if (ra->sequential_count > 2 && ra->ra_window < READAHEAD_MAX) {
            ra->ra_window = ra->ra_window * 2;
            if (ra->ra_window > READAHEAD_MAX) {
                ra->ra_window = READAHEAD_MAX;
            }
        }
    } else {
        /* Non-sequential access - reset */
        ra->sequential_count = 0;
        ra->ra_window = 1;
    }

    /* Prefetch ahead if sequential */
    if (ra->sequential_count > 0) {
        ra_prefetch(ra, block + 1, ra->ra_window);
    }

    ra_add_to_cache(ra, block);
    ra->last_block = block;

    return block;
}

double ra_hit_rate(struct readahead *ra) {
    if (ra->total_reads == 0) return 0.0;
    return (double)ra->prefetch_hits / ra->total_reads;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
