#!/usr/bin/env python3
"""
Reference answer for: f2fs Version Number Not Incremented
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
void vimap_init(struct versioned_imap *vim) {
    for (int i = 0; i < 256; i++) {
        vim->entries[i].addr = -1;
        vim->entries[i].version = 0;
    }
}

bool vimap_update(struct versioned_imap *vim, int inode_num, int32_t new_addr) {
    if (inode_num < 0 || inode_num >= 256) return false;

    vim->entries[inode_num].addr = new_addr;
    vim->entries[inode_num].version++;  /* FIX: Increment version */
    return true;
}

uint32_t vimap_get_version(struct versioned_imap *vim, int inode_num) {
    if (inode_num < 0 || inode_num >= 256) return 0;
    return vim->entries[inode_num].version;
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
