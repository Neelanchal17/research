#!/usr/bin/env python3
"""
Reference answer for: Journaled File System
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void jfs_init(JournaledFS *jfs) {
    memset(jfs, 0, sizeof(JournaledFS));
}

int jfs_begin_txn(JournaledFS *jfs) {
    return jfs->next_txn_id++;
}

bool jfs_write(JournaledFS *jfs, int txn_id, int block_id, const uint8_t *data) {
    if (jfs->entry_count >= MAX_JOURNAL_ENTRIES) return false;
    JournalEntry *e = &jfs->entries[jfs->entry_count++];
    e->lsn = jfs->next_lsn++;
    e->txn_id = txn_id;
    e->block_id = block_id;
    e->state = TXN_ACTIVE;
    memcpy(e->old_data, jfs->disk[block_id], BLOCK_SIZE);
    memcpy(e->new_data, data, BLOCK_SIZE);
    return true;
}

bool jfs_commit(JournaledFS *jfs, int txn_id) {
    for (int i = 0; i < jfs->entry_count; i++) {
        if (jfs->entries[i].txn_id == txn_id && jfs->entries[i].state == TXN_ACTIVE) {
            jfs->entries[i].state = TXN_COMMITTED;
            memcpy(jfs->disk[jfs->entries[i].block_id], jfs->entries[i].new_data, BLOCK_SIZE);
        }
    }
    return true;
}

bool jfs_abort(JournaledFS *jfs, int txn_id) {
    for (int i = 0; i < jfs->entry_count; i++) {
        if (jfs->entries[i].txn_id == txn_id) {
            jfs->entries[i].state = TXN_ABORTED;
        }
    }
    return true;
}

int jfs_checkpoint(JournaledFS *jfs) {
    int checkpointed = 0;
    for (int i = 0; i < jfs->entry_count; i++) {
        if (jfs->entries[i].state == TXN_COMMITTED) {
            jfs->entries[i].state = TXN_CHECKPOINTED;
            checkpointed++;
        }
    }
    return checkpointed;
}

int jfs_recover(JournaledFS *jfs) {
    int recovered = 0;
    for (int i = 0; i < jfs->entry_count; i++) {
        if (jfs->entries[i].state == TXN_COMMITTED) {
            memcpy(jfs->disk[jfs->entries[i].block_id], jfs->entries[i].new_data, BLOCK_SIZE);
            recovered++;
        }
    }
    return recovered;
}

bool jfs_read_block(JournaledFS *jfs, int block_id, uint8_t *out) {
    memcpy(out, jfs->disk[block_id], BLOCK_SIZE);
    return true;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
