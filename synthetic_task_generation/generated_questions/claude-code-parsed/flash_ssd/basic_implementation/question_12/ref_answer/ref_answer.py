#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Basic Implementation - Question 12
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void bmt_init(BlockMappingTable *bmt, int num_logical, int num_physical) {
    bmt->num_logical_blocks = num_logical;
    bmt->num_physical_blocks = num_physical;
    bmt->next_free_physical = 0;

    bmt->logical_to_physical = (int *)malloc(num_logical * sizeof(int));
    bmt->physical_block_used = (bool *)malloc(num_physical * sizeof(bool));

    for (int i = 0; i < num_logical; i++) {
        bmt->logical_to_physical[i] = -1;
    }
    for (int i = 0; i < num_physical; i++) {
        bmt->physical_block_used[i] = false;
    }
}

bool bmt_allocate(BlockMappingTable *bmt, int logical_block) {
    if (logical_block < 0 || logical_block >= bmt->num_logical_blocks) {
        return false;
    }
    if (bmt->logical_to_physical[logical_block] != -1) {
        return false;  // Already allocated
    }

    int phys = bmt_get_free_block(bmt);
    if (phys == -1) {
        return false;  // No free blocks
    }

    bmt->logical_to_physical[logical_block] = phys;
    bmt->physical_block_used[phys] = true;
    return true;
}

int bmt_lookup(BlockMappingTable *bmt, int logical_block) {
    if (logical_block < 0 || logical_block >= bmt->num_logical_blocks) {
        return -1;
    }
    return bmt->logical_to_physical[logical_block];
}

bool bmt_update(BlockMappingTable *bmt, int logical_block, int new_physical) {
    if (logical_block < 0 || logical_block >= bmt->num_logical_blocks ||
        new_physical < 0 || new_physical >= bmt->num_physical_blocks) {
        return false;
    }

    // Free old physical block if mapped
    int old_physical = bmt->logical_to_physical[logical_block];
    if (old_physical != -1) {
        bmt->physical_block_used[old_physical] = false;
    }

    bmt->logical_to_physical[logical_block] = new_physical;
    bmt->physical_block_used[new_physical] = true;
    return true;
}

bool bmt_invalidate(BlockMappingTable *bmt, int logical_block) {
    if (logical_block < 0 || logical_block >= bmt->num_logical_blocks) {
        return false;
    }

    int physical = bmt->logical_to_physical[logical_block];
    if (physical == -1) {
        return false;  // Not mapped
    }

    bmt->physical_block_used[physical] = false;
    bmt->logical_to_physical[logical_block] = -1;
    return true;
}

int bmt_get_free_block(BlockMappingTable *bmt) {
    // First try sequential allocation
    while (bmt->next_free_physical < bmt->num_physical_blocks) {
        if (!bmt->physical_block_used[bmt->next_free_physical]) {
            return bmt->next_free_physical++;
        }
        bmt->next_free_physical++;
    }

    // Search from beginning
    for (int i = 0; i < bmt->num_physical_blocks; i++) {
        if (!bmt->physical_block_used[i]) {
            return i;
        }
    }
    return -1;
}

int bmt_count_used(BlockMappingTable *bmt) {
    int count = 0;
    for (int i = 0; i < bmt->num_physical_blocks; i++) {
        if (bmt->physical_block_used[i]) {
            count++;
        }
    }
    return count;
}

void bmt_destroy(BlockMappingTable *bmt) {
    if (bmt->logical_to_physical) free(bmt->logical_to_physical);
    if (bmt->physical_block_used) free(bmt->physical_block_used);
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
