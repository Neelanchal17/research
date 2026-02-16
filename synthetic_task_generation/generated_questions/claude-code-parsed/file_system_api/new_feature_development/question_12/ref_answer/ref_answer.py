#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 12: File System Event Journal

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
/* Initialize journal */
void journal_init(journal_t *j) {
    memset(j, 0, sizeof(journal_t));
    j->next_seq = 1;
    j->commit_seq = 0;
    j->checkpoint_seq = 0;
}

/* Log operation. Returns sequence number */
uint64_t journal_log(journal_t *j, journal_op_t op, int inode, const char *path) {
    if (j->count >= MAX_JOURNAL_ENTRIES) return 0;

    journal_entry_t *entry = &j->entries[j->count++];
    entry->seq_num = j->next_seq++;
    entry->timestamp = time(NULL);
    entry->op = op;
    entry->inode = inode;
    strncpy(entry->path, path, MAX_PATH - 1);
    entry->new_path[0] = '\\0';
    entry->mode = 0;
    entry->committed = false;

    return entry->seq_num;
}

/* Log rename (needs two paths) */
uint64_t journal_log_rename(journal_t *j, int inode, const char *old_path, const char *new_path) {
    if (j->count >= MAX_JOURNAL_ENTRIES) return 0;

    journal_entry_t *entry = &j->entries[j->count++];
    entry->seq_num = j->next_seq++;
    entry->timestamp = time(NULL);
    entry->op = OP_RENAME;
    entry->inode = inode;
    strncpy(entry->path, old_path, MAX_PATH - 1);
    strncpy(entry->new_path, new_path, MAX_PATH - 1);
    entry->mode = 0;
    entry->committed = false;

    return entry->seq_num;
}

/* Commit all pending entries up to current */
int journal_commit(journal_t *j) {
    for (int i = 0; i < j->count; i++) {
        if (!j->entries[i].committed) {
            j->entries[i].committed = true;
        }
    }

    /* Update commit sequence to the highest sequence in journal */
    if (j->count > 0) {
        j->commit_seq = j->entries[j->count - 1].seq_num;
    }

    return 0;
}

/* Create checkpoint (can discard entries before this) */
int journal_checkpoint(journal_t *j) {
    /* Only checkpoint committed entries */
    j->checkpoint_seq = j->commit_seq;
    return 0;
}

/* Get entries since last checkpoint for replay */
int journal_get_replay_entries(journal_t *j, journal_entry_t *entries, int max_entries) {
    int count = 0;

    for (int i = 0; i < j->count && count < max_entries; i++) {
        if (j->entries[i].seq_num > j->checkpoint_seq) {
            memcpy(&entries[count], &j->entries[i], sizeof(journal_entry_t));
            count++;
        }
    }

    return count;
}

/* Get uncommitted entry count */
int journal_uncommitted_count(journal_t *j) {
    int count = 0;
    for (int i = 0; i < j->count; i++) {
        if (!j->entries[i].committed) {
            count++;
        }
    }
    return count;
}

/* Clear committed entries before checkpoint */
int journal_prune(journal_t *j) {
    int new_count = 0;

    for (int i = 0; i < j->count; i++) {
        /* Keep entries after checkpoint, or uncommitted entries */
        if (j->entries[i].seq_num > j->checkpoint_seq || !j->entries[i].committed) {
            if (new_count != i) {
                memcpy(&j->entries[new_count], &j->entries[i], sizeof(journal_entry_t));
            }
            new_count++;
        }
    }

    j->count = new_count;
    return 0;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
