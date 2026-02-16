#!/usr/bin/env python3
"""
Reference answer for: JBD2 struct transaction Checksum Validation Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
void journal_init(struct journal *j) {
    j->block_count = 0;
    memset(j->blocks, 0, sizeof(j->blocks));
}

void write_transaction(struct journal *j, uint32_t txn_id, uint8_t data[][BLOCK_SIZE], int num_blocks) {
    /* Write begin block */
    struct txn_begin_block *begin = (struct txn_begin_block *)&j->blocks[j->block_count++];
    begin->txn_id = txn_id;
    begin->num_blocks = num_blocks;

    /* Write data blocks and compute checksum */
    uint32_t checksum = 0;
    for (int i = 0; i < num_blocks; i++) {
        memcpy(j->blocks[j->block_count++], data[i], BLOCK_SIZE);
        for (int b = 0; b < BLOCK_SIZE; b++) {
            checksum += data[i][b];
        }
    }

    /* Write end block with checksum */
    struct txn_end_block *end = (struct txn_end_block *)&j->blocks[j->block_count++];
    end->txn_id = txn_id;
    end->checksum = checksum;
    begin->checksum = checksum;
}

bool is_transaction_valid(struct journal *j, int start_block) {
    struct txn_begin_block *begin = (struct txn_begin_block *)&j->blocks[start_block];
    struct txn_end_block *end = (struct txn_end_block *)&j->blocks[start_block + begin->num_blocks + 1];

    /* Verify transaction IDs match */
    if (begin->txn_id != end->txn_id) {
        return false;
    }

    /* Recompute checksum from data blocks */
    uint32_t checksum = 0;
    for (int i = 0; i < begin->num_blocks; i++) {
        uint8_t *block = j->blocks[start_block + 1 + i];
        for (int b = 0; b < BLOCK_SIZE; b++) {
            checksum += block[b];
        }
    }

    /* Verify checksums match */
    if (checksum != begin->checksum || checksum != end->checksum) {
        return false;
    }

    return true;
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
