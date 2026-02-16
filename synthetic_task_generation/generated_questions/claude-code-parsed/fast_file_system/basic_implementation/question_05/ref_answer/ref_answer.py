#!/usr/bin/env python3
"""Reference answer for: Basic Implementation Question 5: Summary Information"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    return """
#include <string.h>

void summary_init(struct ffs_summary *sum) {
    memset(sum, 0, sizeof(*sum));
    for (int i = 0; i < NUM_CG; i++) {
        sum->cg_sum[i].nbfree = BLOCKS_PER_CG;
        sum->cg_sum[i].nifree = INODES_PER_CG;
        sum->cg_sum[i].ndir = 0;
        sum->cg_sum[i].nffree = 0;
    }
    sum->total_free_blocks = BLOCKS_PER_CG * NUM_CG;
    sum->total_free_inodes = INODES_PER_CG * NUM_CG;
    sum->total_dirs = 0;
}

void summary_alloc_block(struct ffs_summary *sum, int cg) {
    if (cg < 0 || cg >= NUM_CG) return;
    if (sum->cg_sum[cg].nbfree > 0) {
        sum->cg_sum[cg].nbfree--;
        sum->total_free_blocks--;
    }
}

void summary_free_block(struct ffs_summary *sum, int cg) {
    if (cg < 0 || cg >= NUM_CG) return;
    sum->cg_sum[cg].nbfree++;
    sum->total_free_blocks++;
}

void summary_alloc_inode(struct ffs_summary *sum, int cg, bool is_dir) {
    if (cg < 0 || cg >= NUM_CG) return;
    if (sum->cg_sum[cg].nifree > 0) {
        sum->cg_sum[cg].nifree--;
        sum->total_free_inodes--;
        if (is_dir) {
            sum->cg_sum[cg].ndir++;
            sum->total_dirs++;
        }
    }
}

void summary_free_inode(struct ffs_summary *sum, int cg, bool was_dir) {
    if (cg < 0 || cg >= NUM_CG) return;
    sum->cg_sum[cg].nifree++;
    sum->total_free_inodes++;
    if (was_dir && sum->cg_sum[cg].ndir > 0) {
        sum->cg_sum[cg].ndir--;
        sum->total_dirs--;
    }
}

int summary_find_best_cg(struct ffs_summary *sum, bool for_dir) {
    int best_cg = 0;
    if (for_dir) {
        uint32_t min_dirs = sum->cg_sum[0].ndir;
        for (int i = 1; i < NUM_CG; i++) {
            if (sum->cg_sum[i].ndir < min_dirs && sum->cg_sum[i].nbfree > 0) {
                min_dirs = sum->cg_sum[i].ndir;
                best_cg = i;
            }
        }
    } else {
        uint32_t max_free = sum->cg_sum[0].nbfree;
        for (int i = 1; i < NUM_CG; i++) {
            if (sum->cg_sum[i].nbfree > max_free) {
                max_free = sum->cg_sum[i].nbfree;
                best_cg = i;
            }
        }
    }
    return best_cg;
}
"""

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
