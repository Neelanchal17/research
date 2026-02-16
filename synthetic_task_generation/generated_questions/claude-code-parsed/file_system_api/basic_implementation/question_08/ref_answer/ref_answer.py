#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 8: File Locking

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
/* Check if two regions overlap */
static bool regions_overlap(uint64_t start1, uint64_t len1, uint64_t start2, uint64_t len2) {
    uint64_t end1 = (len1 == 0) ? UINT64_MAX : start1 + len1;
    uint64_t end2 = (len2 == 0) ? UINT64_MAX : start2 + len2;
    return !(end1 <= start2 || end2 <= start1);
}

/* Initialize lock table */
void lock_table_init(lock_table_t *table) {
    for (int i = 0; i < MAX_LOCKS; i++) {
        table->locks[i].in_use = false;
        table->locks[i].inode = -1;
        table->locks[i].lock_type = 0;
        table->locks[i].owner_pid = -1;
        table->locks[i].start = 0;
        table->locks[i].length = 0;
    }
    table->count = 0;
}

/* Check if lock can be granted without actually acquiring it */
bool lock_would_block(lock_table_t *table, int inode, int pid, int type,
                      uint64_t start, uint64_t length) {
    for (int i = 0; i < MAX_LOCKS; i++) {
        if (!table->locks[i].in_use) continue;
        if (table->locks[i].inode != inode) continue;
        if (table->locks[i].owner_pid == pid) continue;  /* Same process can overlap */

        /* Check if regions overlap */
        if (!regions_overlap(start, length, table->locks[i].start, table->locks[i].length)) {
            continue;
        }

        /* Regions overlap - check lock compatibility */
        /* Shared locks can coexist with shared locks */
        if (type == LOCK_SHARED && table->locks[i].lock_type == LOCK_SHARED) {
            continue;
        }

        /* Any other combination blocks */
        return true;
    }
    return false;
}

/* Try to acquire lock. Returns 0 if granted, -1 if would block */
int lock_acquire(lock_table_t *table, int inode, int pid, int type,
                 uint64_t start, uint64_t length) {
    /* Check for conflicts */
    if (lock_would_block(table, inode, pid, type, start, length)) {
        return -1;
    }

    /* Find empty slot */
    for (int i = 0; i < MAX_LOCKS; i++) {
        if (!table->locks[i].in_use) {
            table->locks[i].in_use = true;
            table->locks[i].inode = inode;
            table->locks[i].lock_type = type;
            table->locks[i].owner_pid = pid;
            table->locks[i].start = start;
            table->locks[i].length = length;
            table->count++;
            return 0;
        }
    }
    return -1;  /* Table full */
}

/* Release lock. Returns 0 on success, -1 if not found */
int lock_release(lock_table_t *table, int inode, int pid,
                 uint64_t start, uint64_t length) {
    for (int i = 0; i < MAX_LOCKS; i++) {
        if (table->locks[i].in_use &&
            table->locks[i].inode == inode &&
            table->locks[i].owner_pid == pid &&
            table->locks[i].start == start &&
            table->locks[i].length == length) {
            table->locks[i].in_use = false;
            table->count--;
            return 0;
        }
    }
    return -1;
}

/* Release all locks held by a process (for process exit) */
void lock_release_all(lock_table_t *table, int pid) {
    for (int i = 0; i < MAX_LOCKS; i++) {
        if (table->locks[i].in_use && table->locks[i].owner_pid == pid) {
            table->locks[i].in_use = false;
            table->count--;
        }
    }
}

/* Count locks on an inode */
int lock_count(lock_table_t *table, int inode) {
    int count = 0;
    for (int i = 0; i < MAX_LOCKS; i++) {
        if (table->locks[i].in_use && table->locks[i].inode == inode) {
            count++;
        }
    }
    return count;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
