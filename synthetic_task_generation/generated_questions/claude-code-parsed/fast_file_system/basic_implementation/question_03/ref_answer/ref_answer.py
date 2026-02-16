#!/usr/bin/env python3
"""Reference answer for: Basic Implementation Question 3: Fragment Management"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    return """
#include <string.h>

void frag_init(struct frag_allocator *fa) {
    fa->num_blocks = MAX_BLOCKS;
    fa->total_free_frags = MAX_BLOCKS * FRAGS_PER_BLOCK;
    for (int i = 0; i < MAX_BLOCKS; i++) {
        fa->blocks[i].frag_bitmap = 0;
        fa->blocks[i].free_frags = FRAGS_PER_BLOCK;
    }
}

int frag_alloc(struct frag_allocator *fa, int num_frags) {
    if (num_frags <= 0 || num_frags > FRAGS_PER_BLOCK) return -1;
    for (int b = 0; b < fa->num_blocks; b++) {
        if (fa->blocks[b].free_frags < num_frags) continue;
        for (int start = 0; start <= FRAGS_PER_BLOCK - num_frags; start++) {
            int found = 1;
            for (int j = 0; j < num_frags; j++) {
                if (fa->blocks[b].frag_bitmap & (1 << (start + j))) { found = 0; break; }
            }
            if (found) {
                for (int j = 0; j < num_frags; j++) fa->blocks[b].frag_bitmap |= (1 << (start + j));
                fa->blocks[b].free_frags -= num_frags;
                fa->total_free_frags -= num_frags;
                return b * FRAGS_PER_BLOCK + start;
            }
        }
    }
    return -1;
}

void frag_free(struct frag_allocator *fa, int frag_addr, int num_frags) {
    int block = frag_addr / FRAGS_PER_BLOCK;
    int offset = frag_addr % FRAGS_PER_BLOCK;
    if (block < 0 || block >= fa->num_blocks) return;
    for (int j = 0; j < num_frags; j++) {
        if (fa->blocks[block].frag_bitmap & (1 << (offset + j))) {
            fa->blocks[block].frag_bitmap &= ~(1 << (offset + j));
            fa->blocks[block].free_frags++;
            fa->total_free_frags++;
        }
    }
}

int frag_expand(struct frag_allocator *fa, int frag_addr, int old_count, int new_count) {
    int block = frag_addr / FRAGS_PER_BLOCK;
    int offset = frag_addr % FRAGS_PER_BLOCK;
    if (block < 0 || block >= fa->num_blocks) return -1;
    if (offset + new_count > FRAGS_PER_BLOCK) return -1;
    int can_expand = 1;
    for (int j = old_count; j < new_count; j++) {
        if (fa->blocks[block].frag_bitmap & (1 << (offset + j))) { can_expand = 0; break; }
    }
    if (can_expand) {
        for (int j = old_count; j < new_count; j++) {
            fa->blocks[block].frag_bitmap |= (1 << (offset + j));
            fa->blocks[block].free_frags--;
            fa->total_free_frags--;
        }
        return frag_addr;
    }
    frag_free(fa, frag_addr, old_count);
    return frag_alloc(fa, new_count);
}
"""

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
