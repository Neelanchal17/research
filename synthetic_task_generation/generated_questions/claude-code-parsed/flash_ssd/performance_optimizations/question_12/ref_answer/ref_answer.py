#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Performance Optimization - Question 12
"""

REFERENCE_IMPLEMENTATION = '''
void rdm_init(ReadDisturbMitigation *rdm, int num_blocks, int pages_per_block, int threshold) {
    rdm->num_blocks = num_blocks;
    rdm->pages_per_block = pages_per_block;
    rdm->read_disturb_threshold = threshold;
    rdm->read_counts = (int *)calloc(num_blocks, sizeof(int));
    rdm->error_counts = (int *)calloc(num_blocks, sizeof(int));
    rdm->refreshes_performed = 0;
    rdm->errors_prevented = 0;
}

void rdm_record_read(ReadDisturbMitigation *rdm, int block) {
    rdm->read_counts[block]++;
}

bool rdm_needs_refresh(ReadDisturbMitigation *rdm, int block) {
    return rdm->read_counts[block] > rdm->read_disturb_threshold;
}

int rdm_refresh_block(ReadDisturbMitigation *rdm, int block) {
    int reads_before = rdm->read_counts[block];
    rdm->read_counts[block] = 0;
    rdm->refreshes_performed++;
    if (reads_before > rdm->read_disturb_threshold) {
        rdm->errors_prevented++;
    }
    return reads_before;
}

int rdm_get_read_count(ReadDisturbMitigation *rdm, int block) {
    return rdm->read_counts[block];
}

int rdm_check_all_blocks(ReadDisturbMitigation *rdm) {
    int refreshed = 0;
    for (int i = 0; i < rdm->num_blocks; i++) {
        if (rdm_needs_refresh(rdm, i)) {
            rdm_refresh_block(rdm, i);
            refreshed++;
        }
    }
    return refreshed;
}

int rdm_get_errors_prevented(ReadDisturbMitigation *rdm) {
    return rdm->errors_prevented;
}

int rdm_get_refreshes(ReadDisturbMitigation *rdm) {
    return rdm->refreshes_performed;
}

void rdm_destroy(ReadDisturbMitigation *rdm) {
    if (rdm->read_counts) free(rdm->read_counts);
    if (rdm->error_counts) free(rdm->error_counts);
}
'''

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
