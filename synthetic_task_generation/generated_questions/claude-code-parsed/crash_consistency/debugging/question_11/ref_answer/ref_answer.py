#!/usr/bin/env python3
"""
Reference answer for: JBD2 struct transaction Dirty struct block Tracking Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
void txn_init(struct global_transaction *txn) {
    txn->num_dirty = 0;
    txn->committed = false;
    for (int i = 0; i < MAX_BLOCKS; i++) {
        txn->dirty_blocks[i] = NULL;
    }
}

void txn_mark_dirty(struct global_transaction *txn, struct block *block) {
    /* Check for duplicates before adding */
    for (int i = 0; i < txn->num_dirty; i++) {
        if (txn->dirty_blocks[i] != NULL &&
            txn->dirty_blocks[i]->block_id == block->block_id) {
            return;  /* Already tracked */
        }
    }

    /* Add to dirty list if space available */
    if (txn->num_dirty < MAX_BLOCKS) {
        txn->dirty_blocks[txn->num_dirty++] = block;
    }
}

bool txn_is_block_dirty(struct global_transaction *txn, int block_id) {
    for (int i = 0; i < txn->num_dirty; i++) {
        if (txn->dirty_blocks[i] != NULL &&
            txn->dirty_blocks[i]->block_id == block_id) {
            return true;
        }
    }
    return false;
}

void txn_reset(struct global_transaction *txn) {
    for (int i = 0; i < txn->num_dirty; i++) {
        txn->dirty_blocks[i] = NULL;
    }
    txn->num_dirty = 0;
    txn->committed = false;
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
