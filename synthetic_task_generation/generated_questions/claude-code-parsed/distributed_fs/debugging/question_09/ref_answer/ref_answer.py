#!/usr/bin/env python3
"""
Reference answer for: Use-After-Free in Handle Invalidation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
// Note: file_handle_t needs a refcount field added:
// typedef struct {
//     uint64_t handle_id;
//     uint32_t generation;
//     char *path;
//     bool valid;
//     int refcount;  // ADD: reference count
// } file_handle_t;

void invalidate_handle(handle_manager_t *mgr, uint64_t handle_id) {
    pthread_mutex_lock(&mgr->lock);

    for (int i = 0; i < mgr->num_handles; i++) {
        if (mgr->handles[i]->handle_id == handle_id) {
            file_handle_t *h = mgr->handles[i];
            h->valid = false;

            // Remove from array but don't free yet
            mgr->handles[i] = mgr->handles[mgr->num_handles - 1];
            mgr->num_handles--;

            // FIX: Only free if no references
            if (h->refcount == 0) {
                free(h->path);
                free(h);
            }
            // Otherwise, last user will free it
            break;
        }
    }

    pthread_mutex_unlock(&mgr->lock);
}

int do_file_operation(handle_manager_t *mgr, pending_op_t *op) {
    pthread_mutex_lock(&mgr->lock);
    file_handle_t *h = op->handle;

    // Check validity while holding lock
    if (!h->valid) {
        pthread_mutex_unlock(&mgr->lock);
        return -1;
    }

    // Increment refcount while holding lock
    h->refcount++;
    pthread_mutex_unlock(&mgr->lock);

    // Perform operation using handle
    // ... uses h->path and other fields ...

    // Decrement refcount and free if needed
    pthread_mutex_lock(&mgr->lock);
    h->refcount--;
    if (!h->valid && h->refcount == 0) {
        free(h->path);
        free(h);
    }
    pthread_mutex_unlock(&mgr->lock);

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
