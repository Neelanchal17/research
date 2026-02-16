#!/usr/bin/env python3
"""
Reference answer for: Flash SSD New Feature - Question 08
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
#define MAX_BAD 256

void bbm_init(BadBlockManager *bbm, int total_blocks, int reserved_blocks) {
    bbm->total_blocks = total_blocks;
    bbm->reserved_blocks = reserved_blocks;
    bbm->num_bad = 0;
    bbm->spare_count = reserved_blocks;
    bbm->bad_blocks = (BadBlockEntry *)calloc(MAX_BAD, sizeof(BadBlockEntry));
    bbm->spare_blocks = (int *)malloc(reserved_blocks * sizeof(int));
    for (int i = 0; i < reserved_blocks; i++) {
        bbm->spare_blocks[i] = total_blocks + i;
    }
}

int bbm_mark_bad(BadBlockManager *bbm, int block, const char *reason) {
    if (bbm->num_bad >= MAX_BAD || bbm->spare_count <= 0) return -1;
    for (int i = 0; i < bbm->num_bad; i++) {
        if (bbm->bad_blocks[i].block == block) return bbm->bad_blocks[i].replacement;
    }
    int replacement = bbm->spare_blocks[--bbm->spare_count];
    bbm->bad_blocks[bbm->num_bad].block = block;
    strncpy(bbm->bad_blocks[bbm->num_bad].reason, reason, 31);
    bbm->bad_blocks[bbm->num_bad].reason[31] = 0;
    bbm->bad_blocks[bbm->num_bad].replacement = replacement;
    bbm->num_bad++;
    return replacement;
}

bool bbm_is_bad(BadBlockManager *bbm, int block) {
    for (int i = 0; i < bbm->num_bad; i++) {
        if (bbm->bad_blocks[i].block == block) return true;
    }
    return false;
}

int bbm_get_replacement(BadBlockManager *bbm, int block) {
    for (int i = 0; i < bbm->num_bad; i++) {
        if (bbm->bad_blocks[i].block == block) return bbm->bad_blocks[i].replacement;
    }
    return -1;
}

int bbm_get_spare_count(BadBlockManager *bbm) {
    return bbm->spare_count;
}

int bbm_get_bad_count(BadBlockManager *bbm) {
    return bbm->num_bad;
}

bool bbm_run_block_test(BadBlockManager *bbm, int block) {
    return !bbm_is_bad(bbm, block);
}

void bbm_destroy(BadBlockManager *bbm) {
    free(bbm->bad_blocks);
    free(bbm->spare_blocks);
}
'''

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
