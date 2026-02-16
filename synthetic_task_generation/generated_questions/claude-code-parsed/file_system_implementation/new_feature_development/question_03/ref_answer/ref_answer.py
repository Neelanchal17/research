#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 3: Quota Management

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void quota_init(struct quota_table *qt) {
    qt->count = 0;
    for (int i = 0; i < MAX_USERS; i++) {
        qt->users[i].uid = 0;
        qt->users[i].block_limit = 0;
        qt->users[i].block_used = 0;
        qt->users[i].inode_limit = 0;
        qt->users[i].inode_used = 0;
    }
}

static int find_user(struct quota_table *qt, uint32_t uid) {
    for (int i = 0; i < qt->count; i++) {
        if (qt->users[i].uid == uid) return i;
    }
    return -1;
}

int quota_set(struct quota_table *qt, uint32_t uid, uint64_t block_limit, uint32_t inode_limit) {
    int idx = find_user(qt, uid);
    if (idx < 0) {
        if (qt->count >= MAX_USERS) return -1;
        idx = qt->count++;
    }
    qt->users[idx].uid = uid;
    qt->users[idx].block_limit = block_limit;
    qt->users[idx].inode_limit = inode_limit;
    return 0;
}

bool quota_check_block(struct quota_table *qt, uint32_t uid, uint64_t blocks) {
    int idx = find_user(qt, uid);
    if (idx < 0) return true;  /* No quota set */
    return (qt->users[idx].block_used + blocks) <= qt->users[idx].block_limit;
}

void quota_update(struct quota_table *qt, uint32_t uid, uint64_t block_used, uint32_t inode_used) {
    int idx = find_user(qt, uid);
    if (idx >= 0) {
        qt->users[idx].block_used = block_used;
        qt->users[idx].inode_used = inode_used;
    }
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
