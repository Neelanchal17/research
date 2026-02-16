#!/usr/bin/env python3
"""
Reference answer for: Flash SSD New Feature - Question 09
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
#define MAX_BLOCKS 1024

void rdm_init(ReadDisturbManager *rdm, int pages_per_block, int read_threshold) {
    rdm->num_blocks = MAX_BLOCKS;
    rdm->pages_per_block = pages_per_block;
    rdm->read_threshold = read_threshold;
    rdm->pending_count = 0;
    rdm->read_counts = (uint32_t *)calloc(MAX_BLOCKS, sizeof(uint32_t));
    rdm->pending_refresh = (bool *)calloc(MAX_BLOCKS, sizeof(bool));
}

void rdm_record_read(ReadDisturbManager *rdm, int block, int page) {
    if (block >= 0 && block < rdm->num_blocks) {
        rdm->read_counts[block]++;
        if (rdm->read_counts[block] > (uint32_t)rdm->read_threshold && !rdm->pending_refresh[block]) {
            rdm->pending_refresh[block] = true;
            rdm->pending_count++;
        }
    }
}

uint32_t rdm_get_read_count(ReadDisturbManager *rdm, int block) {
    if (block >= 0 && block < rdm->num_blocks) {
        return rdm->read_counts[block];
    }
    return 0;
}

bool rdm_needs_refresh(ReadDisturbManager *rdm, int block) {
    if (block >= 0 && block < rdm->num_blocks) {
        return rdm->read_counts[block] > (uint32_t)rdm->read_threshold;
    }
    return false;
}

bool rdm_schedule_refresh(ReadDisturbManager *rdm, int block) {
    if (block >= 0 && block < rdm->num_blocks && !rdm->pending_refresh[block]) {
        rdm->pending_refresh[block] = true;
        rdm->pending_count++;
        return true;
    }
    return false;
}

int rdm_perform_refresh(ReadDisturbManager *rdm, int block) {
    if (block >= 0 && block < rdm->num_blocks) {
        rdm_reset_count(rdm, block);
        if (rdm->pending_refresh[block]) {
            rdm->pending_refresh[block] = false;
            rdm->pending_count--;
        }
        return 0;
    }
    return -1;
}

void rdm_reset_count(ReadDisturbManager *rdm, int block) {
    if (block >= 0 && block < rdm->num_blocks) {
        rdm->read_counts[block] = 0;
    }
}

void rdm_destroy(ReadDisturbManager *rdm) {
    free(rdm->read_counts);
    free(rdm->pending_refresh);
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
