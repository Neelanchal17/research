#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 2: Incremental Checkpoint
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void icp_init(IncrementalCP *icp) {
    for (int i = 0; i < MAX_IMAP_PIECES; i++) {
        for (int j = 0; j < INODES_PER_PIECE; j++) {
            icp->pieces[i].addrs[j] = -1;
        }
        icp->pieces[i].dirty = false;
        icp->piece_disk_addrs[i] = -1;
    }
    icp->last_checkpoint_time = 0;
    icp->current_time = 0;
    icp->dirty_count = 0;
    icp->checkpoint_count = 0;
}

void icp_update_inode(IncrementalCP *icp, int inode_num, int32_t disk_addr) {
    int piece_idx = inode_num / INODES_PER_PIECE;
    int offset = inode_num % INODES_PER_PIECE;

    if (piece_idx >= MAX_IMAP_PIECES) {
        return;
    }

    icp->pieces[piece_idx].addrs[offset] = disk_addr;

    if (!icp->pieces[piece_idx].dirty) {
        icp->pieces[piece_idx].dirty = true;
        icp->dirty_count++;
    }
}

int icp_checkpoint(IncrementalCP *icp, int32_t next_disk_addr) {
    int written = 0;
    int32_t addr = next_disk_addr;

    for (int i = 0; i < MAX_IMAP_PIECES; i++) {
        if (icp->pieces[i].dirty) {
            icp->piece_disk_addrs[i] = addr;
            addr++;
            written++;
            icp->pieces[i].dirty = false;
        }
    }

    icp->dirty_count = 0;
    icp->last_checkpoint_time = icp->current_time;
    icp->checkpoint_count++;

    return written;
}

int icp_get_dirty_count(IncrementalCP *icp) {
    return icp->dirty_count;
}

int icp_get_checkpoint_count(IncrementalCP *icp) {
    return icp->checkpoint_count;
}

void icp_tick(IncrementalCP *icp) {
    icp->current_time++;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
