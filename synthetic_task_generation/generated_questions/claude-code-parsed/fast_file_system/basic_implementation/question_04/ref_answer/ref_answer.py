#!/usr/bin/env python3
"""Reference answer for: Basic Implementation Question 4: Rotational Layout Optimization"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    return """
#include <string.h>

void track_init(struct track_allocator *ta) {
    ta->track_bitmap = 0;
    ta->next_optimal = 0;
    ta->free_count = BLOCKS_PER_TRACK;
}

int track_optimal_next(int current_block) {
    /* Account for processing time: after reading a block, disk rotates further */
    /* Skip at least 1 block due to processing delay */
    int next_block = (current_block + 1 + (ROTOR_ADVANCE / SECTORS_PER_BLOCK) + 1) % BLOCKS_PER_TRACK;
    return next_block;
}

int track_alloc_sequential(struct track_allocator *ta) {
    if (ta->free_count <= 0) return -1;
    int start = ta->next_optimal;
    for (int i = 0; i < BLOCKS_PER_TRACK; i++) {
        int block = (start + i) % BLOCKS_PER_TRACK;
        if (!(ta->track_bitmap & (1 << block))) {
            ta->track_bitmap |= (1 << block);
            ta->free_count--;
            ta->next_optimal = track_optimal_next(block);
            return block;
        }
    }
    return -1;
}

int track_alloc_any(struct track_allocator *ta) {
    if (ta->free_count <= 0) return -1;
    for (int i = 0; i < BLOCKS_PER_TRACK; i++) {
        if (!(ta->track_bitmap & (1 << i))) {
            ta->track_bitmap |= (1 << i);
            ta->free_count--;
            return i;
        }
    }
    return -1;
}

void track_free(struct track_allocator *ta, int block) {
    if (block < 0 || block >= BLOCKS_PER_TRACK) return;
    if (ta->track_bitmap & (1 << block)) {
        ta->track_bitmap &= ~(1 << block);
        ta->free_count++;
    }
}
"""

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
