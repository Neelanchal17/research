#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 12: Metadata Journaling

This file contains the reference implementation that passes all tests.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void mj_init(struct metadata_journal *mj) {
    memset(mj->entries, 0, sizeof(mj->entries));
    mj->head = 0;
    mj->tail = 0;
    mj->current_tx = 0;
    mj->writes = 0;
    mj->updates = 0;
}

int mj_begin_tx(struct metadata_journal *mj) {
    mj->current_tx++;
    return mj->current_tx;
}

int mj_log_update(struct metadata_journal *mj, int block, void *data) {
    /* Check if journal is full */
    int next_head = (mj->head + 1) % JOURNAL_SIZE;
    if (next_head == mj->tail) {
        return -1;  /* Journal full */
    }

    /* Add entry to journal */
    mj->entries[mj->head].block_num = block;
    memcpy(mj->entries[mj->head].data, data, sizeof(mj->entries[mj->head].data));
    mj->entries[mj->head].tx_id = mj->current_tx;
    mj->head = next_head;
    mj->updates++;

    return 0;
}

int mj_commit_tx(struct metadata_journal *mj) {
    if (mj->head == mj->tail) {
        return 0;  /* Nothing to commit */
    }

    /* Write journal entries to disk */
    mj->writes++;

    /* Apply updates and clear journal */
    while (mj->tail != mj->head) {
        /* Simulate applying update */
        mj->tail = (mj->tail + 1) % JOURNAL_SIZE;
    }

    return 0;
}

double mj_updates_per_write(struct metadata_journal *mj) {
    if (mj->writes == 0) return 0.0;
    return (double)mj->updates / mj->writes;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
