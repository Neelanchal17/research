#!/usr/bin/env python3
"""
Reference answer for: Transaction Log Implementation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void txn_log_init(TransactionLog *log, size_t log_size) {
    log->log_size = log_size;
    log->txn_count = 0;
    log->next_txn_id = 0;
}

int txn_log_begin(TransactionLog *log) {
    if (log->txn_count >= MAX_TRANSACTIONS) return -1;
    int idx = log->txn_count++;
    log->transactions[idx].txn_id = log->next_txn_id++;
    log->transactions[idx].state = TXN_ACTIVE;
    log->transactions[idx].write_count = 0;
    return log->transactions[idx].txn_id;
}

static Transaction* find_txn(TransactionLog *log, int txn_id) {
    for (int i = 0; i < log->txn_count; i++) {
        if (log->transactions[i].txn_id == txn_id) return &log->transactions[i];
    }
    return NULL;
}

bool txn_log_write(TransactionLog *log, int txn_id, int block_id, const uint8_t *data, size_t data_len) {
    Transaction *txn = find_txn(log, txn_id);
    if (!txn || txn->state != TXN_ACTIVE || txn->write_count >= MAX_WRITES_PER_TXN) return false;
    WriteRecord *wr = &txn->writes[txn->write_count++];
    wr->block_id = block_id;
    wr->data_len = data_len < MAX_DATA_SIZE ? data_len : MAX_DATA_SIZE;
    memcpy(wr->data, data, wr->data_len);
    return true;
}

bool txn_log_commit(TransactionLog *log, int txn_id) {
    Transaction *txn = find_txn(log, txn_id);
    if (!txn || txn->state != TXN_ACTIVE) return false;
    txn->state = TXN_COMMITTED;
    return true;
}

bool txn_log_abort(TransactionLog *log, int txn_id) {
    Transaction *txn = find_txn(log, txn_id);
    if (!txn || txn->state != TXN_ACTIVE) return false;
    txn->state = TXN_ABORTED;
    return true;
}

int txn_log_get_committed_writes(TransactionLog *log, int txn_id, WriteRecord *out_writes, int max_writes) {
    Transaction *txn = find_txn(log, txn_id);
    if (!txn || txn->state != TXN_COMMITTED) return -1;
    int count = txn->write_count < max_writes ? txn->write_count : max_writes;
    memcpy(out_writes, txn->writes, count * sizeof(WriteRecord));
    return count;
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
