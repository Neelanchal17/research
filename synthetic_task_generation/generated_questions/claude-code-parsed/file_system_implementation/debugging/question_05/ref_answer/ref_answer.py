#!/usr/bin/env python3
"""
Reference answer for: Links Count Not Updated on Unlink
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
int fs_unlink(const char *filename) {
    struct dir_entry *de = lookup_entry(filename);
    if (!de) return -1;

    uint32_t target_ino = de->inode;
    struct inode *inode = get_inode(target_ino);

    /* Remove directory entry */
    de->inode = 0;

    /* Fix: Decrement link count and free inode if no more links */
    inode->nlink--;
    if (inode->nlink == 0) {
        free_inode_blocks(inode);
        free_inode(target_ino);
    }
    write_inode(inode);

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
