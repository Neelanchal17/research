#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 6: File Locking Support

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void lock_init(struct lock_table *lt) {
    lt->lock_count = 0;
    for (int i = 0; i < MAX_LOCKS; i++) {
        lt->locks[i].valid = false;
    }
}

int lock_acquire(struct lock_table *lt, int file_id, int owner, LockType type) {
    /* Check for conflicts */
    for (int i = 0; i < MAX_LOCKS; i++) {
        if (lt->locks[i].valid && lt->locks[i].file_id == file_id) {
            /* Same owner can upgrade/re-acquire */
            if (lt->locks[i].owner == owner) continue;
            /* Exclusive blocks everything */
            if (lt->locks[i].type == LOCK_EXCLUSIVE) return -1;
            /* Shared blocks exclusive */
            if (type == LOCK_EXCLUSIVE) return -1;
        }
    }

    /* Find empty slot */
    for (int i = 0; i < MAX_LOCKS; i++) {
        if (!lt->locks[i].valid) {
            lt->locks[i].file_id = file_id;
            lt->locks[i].owner = owner;
            lt->locks[i].type = type;
            lt->locks[i].valid = true;
            lt->lock_count++;
            return 0;
        }
    }
    return -1;  /* No space */
}

int lock_release(struct lock_table *lt, int file_id, int owner) {
    for (int i = 0; i < MAX_LOCKS; i++) {
        if (lt->locks[i].valid &&
            lt->locks[i].file_id == file_id &&
            lt->locks[i].owner == owner) {
            lt->locks[i].valid = false;
            lt->lock_count--;
            return 0;
        }
    }
    return -1;
}

bool lock_check(struct lock_table *lt, int file_id, LockType requested) {
    for (int i = 0; i < MAX_LOCKS; i++) {
        if (lt->locks[i].valid && lt->locks[i].file_id == file_id) {
            if (lt->locks[i].type == LOCK_EXCLUSIVE) return false;
            if (requested == LOCK_EXCLUSIVE) return false;
        }
    }
    return true;
}

int lock_count_holders(struct lock_table *lt, int file_id) {
    int count = 0;
    for (int i = 0; i < MAX_LOCKS; i++) {
        if (lt->locks[i].valid && lt->locks[i].file_id == file_id) {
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
