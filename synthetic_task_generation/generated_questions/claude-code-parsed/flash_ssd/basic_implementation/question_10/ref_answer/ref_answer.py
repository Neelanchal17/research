#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Basic Implementation - Question 10
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void op_manager_init(OverProvisioningManager *mgr, int total_blocks, double op_percentage) {
    mgr->total_blocks = total_blocks;
    mgr->reserved_blocks = (int)(total_blocks * op_percentage);
    mgr->user_blocks = total_blocks - mgr->reserved_blocks;

    mgr->user_block_free = (bool *)malloc(mgr->user_blocks * sizeof(bool));
    mgr->reserved_block_free = (bool *)malloc(mgr->reserved_blocks * sizeof(bool));

    for (int i = 0; i < mgr->user_blocks; i++) {
        mgr->user_block_free[i] = true;
    }
    for (int i = 0; i < mgr->reserved_blocks; i++) {
        mgr->reserved_block_free[i] = true;
    }

    mgr->free_user_count = mgr->user_blocks;
    mgr->free_reserved_count = mgr->reserved_blocks;
}

int op_manager_get_user_blocks(OverProvisioningManager *mgr) {
    return mgr->user_blocks;
}

int op_manager_get_reserved_blocks(OverProvisioningManager *mgr) {
    return mgr->reserved_blocks;
}

int op_manager_allocate_user_block(OverProvisioningManager *mgr) {
    for (int i = 0; i < mgr->user_blocks; i++) {
        if (mgr->user_block_free[i]) {
            mgr->user_block_free[i] = false;
            mgr->free_user_count--;
            return i;
        }
    }
    return -1;
}

int op_manager_allocate_reserved_block(OverProvisioningManager *mgr) {
    for (int i = 0; i < mgr->reserved_blocks; i++) {
        if (mgr->reserved_block_free[i]) {
            mgr->reserved_block_free[i] = false;
            mgr->free_reserved_count--;
            return mgr->user_blocks + i;
        }
    }
    return -1;
}

void op_manager_return_block(OverProvisioningManager *mgr, int block) {
    if (block < 0 || block >= mgr->total_blocks) {
        return;
    }
    if (block < mgr->user_blocks) {
        if (!mgr->user_block_free[block]) {
            mgr->user_block_free[block] = true;
            mgr->free_user_count++;
        }
    } else {
        int reserved_idx = block - mgr->user_blocks;
        if (!mgr->reserved_block_free[reserved_idx]) {
            mgr->reserved_block_free[reserved_idx] = true;
            mgr->free_reserved_count++;
        }
    }
}

int op_manager_get_free_user_blocks(OverProvisioningManager *mgr) {
    return mgr->free_user_count;
}

void op_manager_destroy(OverProvisioningManager *mgr) {
    if (mgr->user_block_free) free(mgr->user_block_free);
    if (mgr->reserved_block_free) free(mgr->reserved_block_free);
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
