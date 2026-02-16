#!/usr/bin/env python3
"""
Reference answer for: Free Block Merge Not Coalescing (ext2)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
/* Start a new transaction */
int journal_start(struct journal *j) {
    int txn = j->next_sequence;
    j->next_sequence++;
    return txn;
}

/* Log a block to the journal */
int journal_log_block(struct journal *j, int txn, uint32_t blocknr, const char *data, size_t len) {
    int slot = j->tail;
    if ((j->tail + 1) % j->capacity == j->head) {
        return -1;  /* Journal full */
    }

    struct journal_block *jb = &j->blocks[slot];
    jb->sequence = txn;
    jb->type = J_DATA;
    jb->blocknr = blocknr;
    if (len > sizeof(jb->data)) len = sizeof(jb->data);
    memcpy(jb->data, data, len);

    j->tail = (j->tail + 1) % j->capacity;
    return 0;
}

/* Commit a transaction */
int journal_commit(struct journal *j, int txn) {
    int slot = j->tail;
    if ((j->tail + 1) % j->capacity == j->head) {
        return -1;  /* Journal full */
    }

    struct journal_block *jb = &j->blocks[slot];
    jb->sequence = txn;
    jb->type = J_COMMIT;
    jb->blocknr = 0;

    j->tail = (j->tail + 1) % j->capacity;
    return 0;
}

/* Replay journal */
int journal_replay(struct journal *j) {
    int replayed = 0;
    int i = j->head;

    while (i != j->tail) {
        struct journal_block *jb = &j->blocks[i];
        if (jb->type == J_DATA) {
            replayed++;
        }
        i = (i + 1) % j->capacity;
    }

    /* Clear journal after replay */
    j->head = j->tail;
    return replayed;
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
