#!/usr/bin/env python3
"""
Reference answer for: Deadlock in Lock Acquisition Order
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
int rename_file(fs_t *fs, uint64_t src_dir_inode, const char *src_name,
                uint64_t dst_dir_inode, const char *dst_name) {
    directory_t *src_dir = find_directory(fs, src_dir_inode);
    directory_t *dst_dir = find_directory(fs, dst_dir_inode);

    if (!src_dir || !dst_dir) {
        return -1;
    }

    // FIX: Always lock in consistent order by inode number
    directory_t *first, *second;
    if (src_dir->inode < dst_dir->inode) {
        first = src_dir;
        second = dst_dir;
    } else if (src_dir->inode > dst_dir->inode) {
        first = dst_dir;
        second = src_dir;
    } else {
        // Same directory - only need one lock
        first = src_dir;
        second = NULL;
    }

    pthread_mutex_lock(&first->lock);
    if (second) {
        pthread_mutex_lock(&second->lock);
    }

    // Perform the rename operation
    // ... actual rename logic ...

    // Unlock in reverse order
    if (second) {
        pthread_mutex_unlock(&second->lock);
    }
    pthread_mutex_unlock(&first->lock);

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
