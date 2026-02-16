#!/usr/bin/env python3
"""
Reference answer for: Checkpoint Manager Implementation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void checkpoint_init(CheckpointManager *cm, int journal_size) {
    cm->journal_size = journal_size;
    cm->pending_count = 0;
    cm->checkpoint_id = 0;
}

void checkpoint_add_pending(CheckpointManager *cm, int txn_id, int journal_pos, int dest_block, const uint8_t *data, size_t len) {
    if (cm->pending_count < MAX_PENDING) {
        PendingWrite *pw = &cm->pending[cm->pending_count++];
        pw->txn_id = txn_id;
        pw->journal_pos = journal_pos;
        pw->dest_block = dest_block;
        pw->checkpointed = false;
    }
}

int checkpoint_start(CheckpointManager *cm) {
    return cm->checkpoint_id++;
}

bool checkpoint_write(CheckpointManager *cm, int txn_id, int dest_block) {
    for (int i = 0; i < cm->pending_count; i++) {
        if (cm->pending[i].txn_id == txn_id && cm->pending[i].dest_block == dest_block) {
            cm->pending[i].checkpointed = true;
            return true;
        }
    }
    return false;
}

int checkpoint_complete(CheckpointManager *cm, int checkpoint_id) {
    int new_count = 0;
    int cleared = 0;
    for (int i = 0; i < cm->pending_count; i++) {
        if (!cm->pending[i].checkpointed) {
            cm->pending[new_count++] = cm->pending[i];
        } else {
            cleared++;
        }
    }
    cm->pending_count = new_count;
    return cleared;
}

int checkpoint_get_pending_count(CheckpointManager *cm) {
    return cm->pending_count;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
