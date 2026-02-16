#!/usr/bin/env python3
"""
Reference answer for: Stale File Handle Bug - Missing Generation Number Check
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
inode_t *lookup_inode(inode_table_t *table, nfs_fh_t *fh) {
    if (fh->inode >= table->max_inodes) {
        return NULL;
    }

    inode_t *inode = &table->inodes[fh->inode];

    // Check if inode is valid (non-zero generation means allocated)
    if (inode->generation == 0) {
        return NULL;  // Inode not allocated
    }

    // BUG FIX: Check that generation numbers match
    // This prevents accessing a new file with an old file handle
    if (inode->generation != fh->generation) {
        return NULL;  // Stale file handle - inode was reused
    }

    // Return the inode
    return inode;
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
