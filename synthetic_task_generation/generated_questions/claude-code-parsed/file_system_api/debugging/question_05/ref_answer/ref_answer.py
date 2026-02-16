#!/usr/bin/env python3
"""
Reference answer for: Permission Check Bypass (Linux VFS Compatible)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
/* Check if user has requested access - FIXED */
int check_access(file_perms_t *f, user_t *u, int mode) {
    int perms;

    if (u->uid == f->uid) {
        perms = (f->mode >> 6) & 7;  /* Owner perms */
    } else if (u->gid == f->gid) {
        perms = (f->mode >> 3) & 7;  /* Group perms */
    } else {
        perms = f->mode & 7;  /* Other perms */
    }

    if ((perms & mode) == mode) {
        return 0;  /* Access granted */
    }
    return -1;  /* Access denied */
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
