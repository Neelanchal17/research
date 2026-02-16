#!/usr/bin/env python3
"""
Reference answer for: Redo Logging Recovery Manager
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
static int next_txn = 0;

void rrm_init(RedoRecoveryMgr *rm) {
    memset(rm, 0, sizeof(RedoRecoveryMgr));
    next_txn = 0;
}

int rrm_begin_txn(RedoRecoveryMgr *rm) {
    if (rm->active_count >= MAX_ACTIVE_TXNS) return -1;
    int id = next_txn++;
    rm->active_txns[rm->active_count].txn_id = id;
    rm->active_txns[rm->active_count].active = true;
    rm->active_count++;
    LogRecord *r = &rm->log[rm->log_count++];
    r->lsn = rm->next_lsn++;
    r->type = LOG_BEGIN;
    r->txn_id = id;
    return id;
}

uint64_t rrm_log_write(RedoRecoveryMgr *rm, int txn_id, int block_id, const uint8_t *after) {
    LogRecord *r = &rm->log[rm->log_count++];
    r->lsn = rm->next_lsn++;
    r->type = LOG_WRITE;
    r->txn_id = txn_id;
    r->block_id = block_id;
    memcpy(r->after_image, after, BLOCK_SIZE);
    return r->lsn;
}

bool rrm_commit(RedoRecoveryMgr *rm, int txn_id) {
    LogRecord *r = &rm->log[rm->log_count++];
    r->lsn = rm->next_lsn++;
    r->type = LOG_COMMIT;
    r->txn_id = txn_id;
    for (int i = 0; i < rm->log_count; i++) {
        if (rm->log[i].txn_id == txn_id && rm->log[i].type == LOG_WRITE) {
            memcpy(rm->disk[rm->log[i].block_id], rm->log[i].after_image, BLOCK_SIZE);
        }
    }
    return true;
}

bool rrm_abort(RedoRecoveryMgr *rm, int txn_id) {
    LogRecord *r = &rm->log[rm->log_count++];
    r->lsn = rm->next_lsn++;
    r->type = LOG_ABORT;
    r->txn_id = txn_id;
    return true;
}

void rrm_checkpoint(RedoRecoveryMgr *rm) {
    LogRecord *r = &rm->log[rm->log_count++];
    r->lsn = rm->next_lsn++;
    r->type = LOG_CHECKPOINT;
    rm->last_checkpoint_lsn = r->lsn;
}

int rrm_recover(RedoRecoveryMgr *rm) {
    int recovered = 0;
    bool committed[MAX_ACTIVE_TXNS] = {false};
    for (int i = 0; i < rm->log_count; i++) {
        if (rm->log[i].type == LOG_COMMIT) committed[rm->log[i].txn_id] = true;
    }
    for (int i = 0; i < rm->log_count; i++) {
        if (rm->log[i].type == LOG_WRITE && committed[rm->log[i].txn_id]) {
            memcpy(rm->disk[rm->log[i].block_id], rm->log[i].after_image, BLOCK_SIZE);
            recovered++;
        }
    }
    return recovered;
}

bool rrm_read_block(RedoRecoveryMgr *rm, int block_id, uint8_t *out) {
    memcpy(out, rm->disk[block_id], BLOCK_SIZE);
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
