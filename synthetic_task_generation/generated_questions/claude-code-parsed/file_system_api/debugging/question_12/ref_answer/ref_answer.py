#!/usr/bin/env python3
"""
Reference answer for: Hard Link Count Underflow (Linux VFS Compatible)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
void inode_init(struct inode *inode) {
    inode->nlink = 1;  /* Initial link (from directory entry) */
    inode->in_use = true;
}

void inode_link(struct inode *inode) {
    inode->nlink++;
}

int inode_unlink(struct inode *inode) {
    /* Fixed: Underflow protection */
    if (inode->nlink <= 0) {
        return inode->nlink;  /* Already at 0 or below */
    }
    inode->nlink--;
    return inode->nlink;
}

bool inode_should_free(struct inode *inode) {
    return inode->nlink == 0;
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
