#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 3: Block Liveness Check
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void liveness_init(LivenessChecker *lc, int32_t *imap, size_t imap_size,
                   InodeData *inodes, size_t inodes_size, size_t blocks_per_seg) {
    lc->imap = imap;
    lc->imap_size = imap_size;
    lc->inodes = inodes;
    lc->inodes_size = inodes_size;
    lc->blocks_per_segment = blocks_per_seg;
}

int32_t liveness_get_disk_addr(LivenessChecker *lc, int segment, int offset) {
    return (int32_t)(segment * lc->blocks_per_segment + offset);
}

bool liveness_is_live(LivenessChecker *lc, int segment, int offset,
                      int entry_inode, int entry_block_offset) {
    int32_t disk_addr = liveness_get_disk_addr(lc, segment, offset);

    /* Check if inode exists and is in valid range */
    if (entry_inode < 0 || (size_t)entry_inode >= lc->imap_size) {
        return false;
    }

    int32_t inode_addr = lc->imap[entry_inode];
    if (inode_addr < 0 || (size_t)inode_addr >= lc->inodes_size) {
        return false;  /* Inode not allocated or invalid */
    }

    if (entry_block_offset == -1) {
        /* This is an inode block - check if imap still points to this location */
        return inode_addr == disk_addr;
    } else {
        /* This is a data block - check if inode still references this block */
        InodeData *inode = &lc->inodes[inode_addr];
        if (entry_block_offset >= inode->num_blocks || entry_block_offset < 0) {
            return false;
        }
        return inode->block_pointers[entry_block_offset] == disk_addr;
    }
}

int liveness_count_live(LivenessChecker *lc, int segment, int *summary_inodes,
                        int *summary_offsets, int num_entries) {
    int count = 0;
    for (int i = 0; i < num_entries; i++) {
        if (liveness_is_live(lc, segment, i, summary_inodes[i], summary_offsets[i])) {
            count++;
        }
    }
    return count;
}

double liveness_utilization(LivenessChecker *lc, int segment, int *summary_inodes,
                            int *summary_offsets, int num_entries) {
    if (num_entries == 0) {
        return 0.0;
    }
    int live_count = liveness_count_live(lc, segment, summary_inodes, summary_offsets, num_entries);
    return (double)live_count / (double)num_entries;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
