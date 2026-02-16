#!/usr/bin/env python3
"""
Reference answer for: JBD2 Recovery Replay Order Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
void recovery_init(struct recovery_state *rs) {
    rs->txn_count = 0;
    memset(rs->blocks, 0, sizeof(rs->blocks));
}

void recovery_add_txn(struct recovery_state *rs, int txn_id, bool committed) {
    if (rs->txn_count < MAX_TXNS) {
        rs->txns[rs->txn_count].txn_id = txn_id;
        rs->txns[rs->txn_count].committed = committed;
        rs->txns[rs->txn_count].write_count = 0;
        rs->txn_count++;
    }
}

void recovery_add_write(struct recovery_state *rs, int txn_id, int block_id, int value) {
    for (int i = 0; i < rs->txn_count; i++) {
        if (rs->txns[i].txn_id == txn_id) {
            int wc = rs->txns[i].write_count;
            if (wc < MAX_WRITES) {
                rs->txns[i].writes[wc].block_id = block_id;
                rs->txns[i].writes[wc].value = value;
                rs->txns[i].write_count++;
            }
            return;
        }
    }
}

void recovery_replay(struct recovery_state *rs) {
    /* Replay transactions in order (oldest to newest, 0 to txn_count-1) */
    for (int i = 0; i < rs->txn_count; i++) {
        struct transaction *txn = &rs->txns[i];

        /* Only replay committed transactions */
        if (!txn->committed) {
            continue;
        }

        for (int j = 0; j < txn->write_count; j++) {
            rs->blocks[txn->writes[j].block_id] = txn->writes[j].value;
        }
    }
}

int recovery_get_block(struct recovery_state *rs, int block_id) {
    return rs->blocks[block_id];
}
'''

def get_reference_answer() -> dict:
    """Return the reference answer."""
    return {
        "answer": MCQ_ANSWER,
        "code": REFERENCE_CODE
    }

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=MCQ_ANSWER, code=REFERENCE_CODE)

if __name__ == "__main__":
    ans = get_reference_answer()
    print(f"MCQ Answer: {ans['answer']}")
    print(f"Reference Code:\n{ans['code']}")
