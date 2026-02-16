#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 12: Journal Checkpointing

This file contains the reference implementation that passes all tests.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void journal_init(struct journal *jnl) {
    jnl->head = 0;
    jnl->tail = 0;
    jnl->next_tx_id = 1;
    jnl->checkpoint_tx = 0;
    jnl->used_entries = 0;
    for (int i = 0; i < JOURNAL_SIZE; i++) {
        jnl->entries[i].committed = false;
        jnl->entries[i].checkpointed = false;
    }
}

uint32_t journal_begin(struct journal *jnl) {
    return jnl->next_tx_id++;
}

int journal_write(struct journal *jnl, uint32_t tx_id, uint32_t block, const void *data) {
    /* Find slot in journal */
    int idx = jnl->tail;

    /* Check if journal is full */
    if (jnl->used_entries >= JOURNAL_SIZE) {
        return -1;  /* Journal full */
    }

    jnl->entries[idx].tx_id = tx_id;
    jnl->entries[idx].block_num = block;
    if (data) {
        memcpy(jnl->entries[idx].data, data, 64);
    }
    jnl->entries[idx].committed = false;
    jnl->entries[idx].checkpointed = false;

    jnl->tail = (jnl->tail + 1) % JOURNAL_SIZE;
    jnl->used_entries++;

    return 0;
}

int journal_commit(struct journal *jnl, uint32_t tx_id) {
    /* Mark all entries for this transaction as committed */
    for (int i = 0; i < JOURNAL_SIZE; i++) {
        if (jnl->entries[i].tx_id == tx_id && !jnl->entries[i].checkpointed) {
            jnl->entries[i].committed = true;
        }
    }
    return 0;
}

int journal_checkpoint(struct journal *jnl, uint32_t up_to_tx) {
    int checkpointed = 0;

    /* Checkpoint all committed transactions up to the given tx_id */
    for (int i = 0; i < JOURNAL_SIZE; i++) {
        if (jnl->entries[i].committed &&
            !jnl->entries[i].checkpointed &&
            jnl->entries[i].tx_id <= up_to_tx) {
            jnl->entries[i].checkpointed = true;
            jnl->used_entries--;
            checkpointed++;
        }
    }

    jnl->checkpoint_tx = up_to_tx;

    /* Advance head past checkpointed entries */
    while (jnl->used_entries > 0 && jnl->entries[jnl->head].checkpointed) {
        jnl->head = (jnl->head + 1) % JOURNAL_SIZE;
    }

    return checkpointed;
}

int journal_recover(struct journal *jnl) {
    int recovered = 0;

    /* Replay all committed but not checkpointed transactions */
    for (int i = 0; i < JOURNAL_SIZE; i++) {
        if (jnl->entries[i].committed && !jnl->entries[i].checkpointed) {
            /* In real implementation, would write data to disk */
            recovered++;
        }
    }

    return recovered;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
