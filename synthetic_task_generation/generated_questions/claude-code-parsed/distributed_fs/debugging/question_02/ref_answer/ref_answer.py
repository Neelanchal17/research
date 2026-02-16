#!/usr/bin/env python3
"""
Reference answer for: Race Condition in Callback Handling
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
int handle_delegation_recall(nfs_inode_t *inode, uint64_t stateid) {
    // FIX: Must acquire lock BEFORE accessing inode->delegation
    pthread_mutex_lock(&inode->lock);

    delegation_t *deleg = inode->delegation;

    if (deleg == NULL) {
        pthread_mutex_unlock(&inode->lock);
        return -1;  // No delegation
    }

    if (deleg->stateid != stateid) {
        pthread_mutex_unlock(&inode->lock);
        return -1;  // Wrong delegation
    }

    // Mark delegation as invalid
    deleg->valid = false;

    // Wait for all users to release
    while (deleg->refcount > 0) {
        pthread_mutex_unlock(&inode->lock);
        usleep(1000);
        pthread_mutex_lock(&inode->lock);
    }

    // Free the delegation
    // Note: In test harness, delegation is stack allocated, don't free
    // free(deleg);
    inode->delegation = NULL;

    pthread_mutex_unlock(&inode->lock);
    return 0;
}

// Called by main thread to use delegation
delegation_t *acquire_delegation(nfs_inode_t *inode) {
    pthread_mutex_lock(&inode->lock);
    delegation_t *deleg = inode->delegation;
    if (deleg && deleg->valid) {
        deleg->refcount++;
        pthread_mutex_unlock(&inode->lock);
        return deleg;
    }
    pthread_mutex_unlock(&inode->lock);
    return NULL;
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
