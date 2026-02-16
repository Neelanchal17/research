#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 9: Segment Summary Compression
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void csum_init(CompressedSummary *cs) {
    cs->num_runs = 0;
    cs->total_blocks = 0;
    for (int i = 0; i < MAX_BLOCKS; i++) {
        cs->runs[i].inode = -1;
        cs->runs[i].start_offset = -1;
        cs->runs[i].count = 0;
    }
}

bool csum_add_block(CompressedSummary *cs, int32_t inode, int32_t offset) {
    /* Check if can extend last run */
    if (cs->num_runs > 0) {
        SummaryRun *last = &cs->runs[cs->num_runs - 1];
        if (last->inode == inode &&
            last->start_offset + last->count == offset) {
            last->count++;
            cs->total_blocks++;
            return true;
        }
    }

    /* Need new run */
    if (cs->num_runs >= MAX_BLOCKS) {
        return false;
    }

    cs->runs[cs->num_runs].inode = inode;
    cs->runs[cs->num_runs].start_offset = offset;
    cs->runs[cs->num_runs].count = 1;
    cs->num_runs++;
    cs->total_blocks++;

    return true;
}

int32_t csum_get_inode(CompressedSummary *cs, int block_index) {
    if (block_index < 0 || block_index >= cs->total_blocks) {
        return -1;
    }

    int idx = block_index;
    for (int i = 0; i < cs->num_runs; i++) {
        if (idx < cs->runs[i].count) {
            return cs->runs[i].inode;
        }
        idx -= cs->runs[i].count;
    }

    return -1;
}

double csum_get_ratio(CompressedSummary *cs) {
    if (cs->num_runs == 0) {
        return 0.0;
    }
    return (double)cs->total_blocks / (double)cs->num_runs;
}

int csum_get_total(CompressedSummary *cs) {
    return cs->total_blocks;
}

int csum_get_runs(CompressedSummary *cs) {
    return cs->num_runs;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
