#!/usr/bin/env python3
"""Reference answer for: Basic Implementation Question 6: Large File Handling"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    return """
#include <string.h>

void large_init(struct ffs_large *lf) {
    memset(lf, 0, sizeof(*lf));
    for (int i = 0; i < NUM_CG; i++) {
        lf->cg[i].free_blocks = BLOCKS_PER_CG;
    }
    lf->file_count = 0;
}

int large_file_create(struct ffs_large *lf, int preferred_cg) {
    if (lf->file_count >= 16) return -1;
    if (preferred_cg < 0 || preferred_cg >= NUM_CG) preferred_cg = 0;

    int file_id = lf->file_count++;
    lf->files[file_id].inode_cg = preferred_cg;
    lf->files[file_id].current_cg = preferred_cg;
    lf->files[file_id].blocks_in_current_cg = 0;
    lf->files[file_id].total_blocks = 0;
    return file_id;
}

int large_file_alloc_block(struct ffs_large *lf, int file_id) {
    if (file_id < 0 || file_id >= lf->file_count) return -1;

    struct large_file *f = &lf->files[file_id];

    if (f->blocks_in_current_cg >= MAX_BLOCKS_PER_CG) {
        int next_cg = (f->current_cg + 1) % NUM_CG;
        f->current_cg = next_cg;
        f->blocks_in_current_cg = 0;
    }

    if (lf->cg[f->current_cg].free_blocks <= 0) return -1;

    lf->cg[f->current_cg].free_blocks--;
    f->blocks_in_current_cg++;
    f->total_blocks++;

    return f->current_cg * BLOCKS_PER_CG + (BLOCKS_PER_CG - lf->cg[f->current_cg].free_blocks - 1);
}

int large_file_get_cg(struct ffs_large *lf, int file_id) {
    if (file_id < 0 || file_id >= lf->file_count) return -1;
    return lf->files[file_id].current_cg;
}

int large_file_blocks(struct ffs_large *lf, int file_id) {
    if (file_id < 0 || file_id >= lf->file_count) return 0;
    return lf->files[file_id].total_blocks;
}
"""

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
