#!/usr/bin/env python3
"""
Reference answer for: Backup Superblock Location Wrong (ext2)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
/* Find quota entry for a UID */
struct quota *quota_get(struct quota_manager *mgr, uint64_t uid) {
    for (int i = 0; i < mgr->count; i++) {
        if (mgr->quotas[i].uid == uid) {
            return &mgr->quotas[i];
        }
    }
    return NULL;
}

/* Set quota limits for a UID */
int quota_set(struct quota_manager *mgr, uint64_t uid, uint64_t bytes_limit, uint32_t inodes_limit) {
    /* Check if quota already exists */
    struct quota *q = quota_get(mgr, uid);
    if (q) {
        q->bytes_limit = bytes_limit;
        q->inodes_limit = inodes_limit;
        return 0;
    }

    /* Create new quota entry */
    if (mgr->count >= mgr->capacity) return -1;

    q = &mgr->quotas[mgr->count];
    q->uid = uid;
    q->bytes_used = 0;
    q->bytes_limit = bytes_limit;
    q->inodes_used = 0;
    q->inodes_limit = inodes_limit;
    mgr->count++;
    return 0;
}

/* Check if usage would be within limits */
int quota_check(struct quota_manager *mgr, uint64_t uid, uint64_t bytes, uint32_t inodes) {
    struct quota *q = quota_get(mgr, uid);
    if (!q) return -1;  /* No quota defined */

    if (q->bytes_used + bytes > q->bytes_limit) return -1;
    if (q->inodes_used + inodes > q->inodes_limit) return -1;
    return 0;
}

/* Charge usage to quota */
int quota_charge(struct quota_manager *mgr, uint64_t uid, uint64_t bytes, uint32_t inodes) {
    struct quota *q = quota_get(mgr, uid);
    if (!q) return -1;

    if (quota_check(mgr, uid, bytes, inodes) != 0) return -1;

    q->bytes_used += bytes;
    q->inodes_used += inodes;
    return 0;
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
