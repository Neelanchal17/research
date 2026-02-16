#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 9: File Read-Ahead

This file contains the reference implementation that passes all tests.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void ra_init(struct readahead_state *ras, uint32_t file_id, uint32_t max_ra) {
    ras->file_id = file_id;
    ras->last_block = 0;
    ras->ra_start = 0;
    ras->ra_size = 2;  /* Start with small window */
    ras->ra_max = max_ra;
    ras->sequential_count = 0;
    ras->active = false;
}

int ra_submit(struct readahead_state *ras, struct ra_cache *cache, uint32_t block) {
    int prefetched = 0;

    if (!ras->active) {
        /* First access */
        ras->last_block = block;
        ras->active = true;
        ras->sequential_count = 1;
        cache->count = 0;
        return 0;
    }

    /* Check if sequential */
    if (block == ras->last_block + 1) {
        ras->sequential_count++;

        /* Trigger read-ahead after detecting sequential pattern */
        if (ras->sequential_count >= 3) {
            /* Prefetch next blocks */
            ras->ra_start = block + 1;
            cache->count = 0;
            for (uint32_t i = 0; i < ras->ra_size && i < ras->ra_max; i++) {
                cache->blocks[cache->count++] = ras->ra_start + i;
                prefetched++;
            }

            /* Grow window */
            if (ras->ra_size < ras->ra_max) {
                ras->ra_size = ras->ra_size * 2;
                if (ras->ra_size > ras->ra_max) {
                    ras->ra_size = ras->ra_max;
                }
            }
        }
    } else {
        /* Random access - reset */
        ras->sequential_count = 1;
        ras->ra_size = 2;
    }

    ras->last_block = block;
    return prefetched;
}

void ra_reset(struct readahead_state *ras) {
    ras->sequential_count = 0;
    ras->ra_size = 2;
    ras->active = false;
}

bool ra_should_prefetch(struct readahead_state *ras, uint32_t block) {
    return ras->active && ras->sequential_count >= 3 && block == ras->last_block + 1;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
