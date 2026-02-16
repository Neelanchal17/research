#!/usr/bin/env python3
"""Reference answer for: Basic Implementation Question 9: Block Bitmap Per Cylinder Group"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    return """
#include <string.h>

void ffs_block_init(struct ffs_blocks *fb) {
    memset(fb, 0, sizeof(*fb));
    fb->total_free = BLOCKS_PER_CG * NUM_CG;
    for (int i = 0; i < NUM_CG; i++) {
        memset(fb->cg_maps[i].bitmap, 0, BITMAP_SIZE);
        fb->cg_maps[i].free_count = BLOCKS_PER_CG;
        fb->cg_maps[i].first_free_hint = 0;
    }
}

int ffs_block_alloc(struct ffs_blocks *fb, int cg) {
    if (cg < 0 || cg >= NUM_CG) return -1;
    if (fb->cg_maps[cg].free_count <= 0) return -1;
    int start = fb->cg_maps[cg].first_free_hint;
    for (int i = 0; i < BLOCKS_PER_CG; i++) {
        int block = (start + i) % BLOCKS_PER_CG;
        int byte = block / 8;
        int bit = block % 8;
        if (!(fb->cg_maps[cg].bitmap[byte] & (1 << bit))) {
            fb->cg_maps[cg].bitmap[byte] |= (1 << bit);
            fb->cg_maps[cg].free_count--;
            fb->total_free--;
            fb->cg_maps[cg].first_free_hint = (block + 1) % BLOCKS_PER_CG;
            return block;
        }
    }
    return -1;
}

void ffs_block_free(struct ffs_blocks *fb, int cg, int block) {
    if (cg < 0 || cg >= NUM_CG) return;
    if (block < 0 || block >= BLOCKS_PER_CG) return;
    int byte = block / 8;
    int bit = block % 8;
    if (fb->cg_maps[cg].bitmap[byte] & (1 << bit)) {
        fb->cg_maps[cg].bitmap[byte] &= ~(1 << bit);
        fb->cg_maps[cg].free_count++;
        fb->total_free++;
        if (block < fb->cg_maps[cg].first_free_hint) {
            fb->cg_maps[cg].first_free_hint = block;
        }
    }
}

bool ffs_block_is_free(struct ffs_blocks *fb, int cg, int block) {
    if (cg < 0 || cg >= NUM_CG) return false;
    if (block < 0 || block >= BLOCKS_PER_CG) return false;
    int byte = block / 8;
    int bit = block % 8;
    return !(fb->cg_maps[cg].bitmap[byte] & (1 << bit));
}

int ffs_block_count_free(struct ffs_blocks *fb, int cg) {
    if (cg < 0 || cg >= NUM_CG) return 0;
    return fb->cg_maps[cg].free_count;
}
"""

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
