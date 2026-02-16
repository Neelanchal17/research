#!/usr/bin/env python3
"""
Reference answer for: Copy-on-Write Block Manager
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void cow_init(COWBlockManager *mgr, int total_blocks) {
    mgr->total_blocks = total_blocks < MAX_BLOCKS ? total_blocks : MAX_BLOCKS;
    // Reserve total_blocks physical blocks for initial mapping
    // Free blocks start after that
    mgr->free_count = MAX_BLOCKS - mgr->total_blocks;
    for (int i = 0; i < MAX_BLOCKS; i++) {
        mgr->logical_to_physical[i] = i;
        mgr->has_pending[i] = false;
    }
}

bool cow_read_block(COWBlockManager *mgr, int block_id, uint8_t *out) {
    if (block_id < 0 || block_id >= mgr->total_blocks) return false;
    int phys = mgr->logical_to_physical[block_id];
    memcpy(out, mgr->blocks[phys], BLOCK_SIZE);
    return true;
}

int cow_write_block(COWBlockManager *mgr, int block_id, const uint8_t *data) {
    if (block_id < 0 || block_id >= mgr->total_blocks) return -1;
    if (mgr->free_count <= 0) return -1;
    // Allocate from the free pool which starts at total_blocks
    int new_phys = MAX_BLOCKS - mgr->free_count;
    mgr->free_count--;
    memcpy(mgr->blocks[new_phys], data, BLOCK_SIZE);
    mgr->pending_phys[block_id] = new_phys;
    mgr->has_pending[block_id] = true;
    return new_phys;
}

bool cow_commit(COWBlockManager *mgr) {
    for (int i = 0; i < mgr->total_blocks; i++) {
        if (mgr->has_pending[i]) {
            mgr->logical_to_physical[i] = mgr->pending_phys[i];
            mgr->has_pending[i] = false;
        }
    }
    return true;
}

bool cow_abort(COWBlockManager *mgr) {
    for (int i = 0; i < mgr->total_blocks; i++) {
        if (mgr->has_pending[i]) {
            mgr->free_count++;
            mgr->has_pending[i] = false;
        }
    }
    return true;
}

int cow_get_block_mapping(COWBlockManager *mgr, int logical) {
    if (logical < 0 || logical >= mgr->total_blocks) return -1;
    return mgr->logical_to_physical[logical];
}

int cow_get_free_count(COWBlockManager *mgr) {
    return mgr->free_count;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
