#!/usr/bin/env python3
"""
Reference answer for: Recovery Manager Implementation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void recovery_init(RecoveryManager *rm) {
    rm->record_count = 0;
    rm->committed_count = 0;
    rm->aborted_count = 0;
}

void recovery_add_record(RecoveryManager *rm, RecordType type, int txn_id, int block_id, const uint8_t *data, size_t len) {
    if (rm->record_count >= MAX_LOG_RECORDS) return;
    LogRecord *r = &rm->records[rm->record_count++];
    r->type = type;
    r->txn_id = txn_id;
    r->block_id = block_id;
    if (data && len > 0) {
        memcpy(r->data, data, len < MAX_DATA_SIZE ? len : MAX_DATA_SIZE);
        r->data_len = len;
    } else {
        r->data_len = 0;
    }
}

static bool is_txn_committed(RecoveryManager *rm, int txn_id) {
    for (int i = 0; i < rm->record_count; i++) {
        if (rm->records[i].txn_id == txn_id && rm->records[i].type == REC_COMMIT) return true;
    }
    return false;
}

int recovery_recover(RecoveryManager *rm, ReplayWrite *out_writes, int max_writes) {
    rm->committed_count = 0;
    rm->aborted_count = 0;
    int write_count = 0;

    for (int i = 0; i < rm->record_count; i++) {
        LogRecord *r = &rm->records[i];
        if (r->type == REC_COMMIT) {
            rm->committed_txns[rm->committed_count++] = r->txn_id;
        } else if (r->type == REC_ABORT) {
            rm->aborted_txns[rm->aborted_count++] = r->txn_id;
        }
    }

    for (int i = 0; i < rm->record_count; i++) {
        LogRecord *r = &rm->records[i];
        if (r->type == REC_WRITE && is_txn_committed(rm, r->txn_id)) {
            if (out_writes && write_count < max_writes) {
                out_writes[write_count].block_id = r->block_id;
                memcpy(out_writes[write_count].data, r->data, r->data_len);
                out_writes[write_count].data_len = r->data_len;
            }
            write_count++;
        }
    }
    return write_count;
}

bool recovery_is_committed(RecoveryManager *rm, int txn_id) {
    for (int i = 0; i < rm->committed_count; i++) {
        if (rm->committed_txns[i] == txn_id) return true;
    }
    return false;
}

bool recovery_is_aborted(RecoveryManager *rm, int txn_id) {
    for (int i = 0; i < rm->aborted_count; i++) {
        if (rm->aborted_txns[i] == txn_id) return true;
    }
    return false;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
