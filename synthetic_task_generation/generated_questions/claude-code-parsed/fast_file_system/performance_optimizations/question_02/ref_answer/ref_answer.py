#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 2: Fragment Coalescing

This file contains the reference implementation that passes all tests.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void fm_init(struct frag_manager *fm) {
    memset(fm->frag_bitmap, 0, sizeof(fm->frag_bitmap));
    fm->total_frags_used = 0;
    fm->total_allocs = 0;
    fm->coalesce_count = 0;
}

int fm_alloc_frags(struct frag_manager *fm, int count) {
    if (count <= 0 || count > FRAGS_PER_BLOCK) return -1;

    /* Search for contiguous free fragments */
    for (int block = 0; block < MAX_BLOCKS; block++) {
        for (int start_frag = 0; start_frag <= FRAGS_PER_BLOCK - count; start_frag++) {
            int found = 1;
            for (int i = 0; i < count; i++) {
                if (fm->frag_bitmap[block] & (1 << (start_frag + i))) {
                    found = 0;
                    break;
                }
            }
            if (found) {
                /* Allocate the fragments */
                for (int i = 0; i < count; i++) {
                    fm->frag_bitmap[block] |= (1 << (start_frag + i));
                }
                fm->total_frags_used += count;
                fm->total_allocs++;
                return block * FRAGS_PER_BLOCK + start_frag;
            }
        }
    }

    return -1;  /* No space found */
}

void fm_free_frags(struct frag_manager *fm, int start, int count) {
    if (start < 0 || count <= 0) return;

    int block = start / FRAGS_PER_BLOCK;
    int frag = start % FRAGS_PER_BLOCK;

    if (block >= MAX_BLOCKS) return;

    for (int i = 0; i < count && (frag + i) < FRAGS_PER_BLOCK; i++) {
        if (fm->frag_bitmap[block] & (1 << (frag + i))) {
            fm->frag_bitmap[block] &= ~(1 << (frag + i));
            fm->total_frags_used--;
        }
    }

    /* Check if block is now empty - coalesced */
    if (fm->frag_bitmap[block] == 0) {
        fm->coalesce_count++;
    }
}

double fm_utilization(struct frag_manager *fm) {
    int total_frags = MAX_BLOCKS * FRAGS_PER_BLOCK;
    if (total_frags == 0) return 0.0;
    return (double)fm->total_frags_used / total_frags;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
