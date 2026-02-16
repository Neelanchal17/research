#!/usr/bin/env python3
"""Reference answer for: Basic Implementation Question 12: Cylinder Group Descriptor"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    return """
#include <string.h>

void cgd_init(struct cg_manager *cm) {
    memset(cm, 0, sizeof(*cm));
    for (int i = 0; i < NUM_CG; i++) {
        cm->descs[i].cg_magic = CG_MAGIC;
        cm->descs[i].cg_num = i;
        cm->descs[i].cg_cgx = i;
        cm->descs[i].cg_time = 0;
        cm->descs[i].cg_ndblk = BLOCKS_PER_CG;
        cm->descs[i].cg_nifree = INODES_PER_CG;
        cm->descs[i].cg_nbfree = BLOCKS_PER_CG;
        cm->descs[i].cg_nffree = BLOCKS_PER_CG * FRAGS_PER_BLOCK;
        cm->descs[i].cg_ndir = 0;
        cm->descs[i].cg_inode_offset = 2;
        cm->descs[i].cg_block_offset = 2 + (INODES_PER_CG / 8);
    }
}

void cgd_update_time(struct cg_manager *cm, int cg, uint32_t time) {
    if (cg < 0 || cg >= NUM_CG) return;
    cm->descs[cg].cg_time = time;
}

void cgd_alloc_inode(struct cg_manager *cm, int cg, bool is_dir) {
    if (cg < 0 || cg >= NUM_CG) return;
    if (cm->descs[cg].cg_nifree > 0) {
        cm->descs[cg].cg_nifree--;
        if (is_dir) cm->descs[cg].cg_ndir++;
    }
}

void cgd_free_inode(struct cg_manager *cm, int cg, bool was_dir) {
    if (cg < 0 || cg >= NUM_CG) return;
    cm->descs[cg].cg_nifree++;
    if (was_dir && cm->descs[cg].cg_ndir > 0) cm->descs[cg].cg_ndir--;
}

void cgd_alloc_blocks(struct cg_manager *cm, int cg, int count) {
    if (cg < 0 || cg >= NUM_CG) return;
    if (cm->descs[cg].cg_nbfree >= (uint32_t)count) {
        cm->descs[cg].cg_nbfree -= count;
    }
}

void cgd_free_blocks(struct cg_manager *cm, int cg, int count) {
    if (cg < 0 || cg >= NUM_CG) return;
    cm->descs[cg].cg_nbfree += count;
}

struct cg_descriptor* cgd_get(struct cg_manager *cm, int cg) {
    if (cg < 0 || cg >= NUM_CG) return 0;
    return &cm->descs[cg];
}
"""

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
