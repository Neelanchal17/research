#!/usr/bin/env python3
"""
Reference answer for: Inode Reference Leak on Error
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
int file_open(int inum, int flags) {
    struct inode *inode = inode_get(inum);
    if (!inode) return -1;

    /* Validate flags */
    if (flags < 0) {
        /* Fix: Release inode reference on error */
        inode_put(inode);
        return -1;
    }

    /* More validation */
    if (inode->size > 1000000) {
        /* Fix: Release inode reference on error */
        inode_put(inode);
        return -1;
    }

    return inum;  /* Success - reference kept for open file */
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
