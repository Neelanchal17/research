#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 2: Symbolic Link Support

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void symlink_init(struct symlink_inode *si, const char *target) {
    si->mode = S_IFLNK;
    strncpy(si->target, target, MAX_PATH - 1);
    si->target[MAX_PATH - 1] = '\\0';
    si->size = strlen(target);
}

int symlink_read(struct symlink_inode *si, char *buf, int buflen) {
    int len = strlen(si->target);
    if (len >= buflen) len = buflen - 1;
    memcpy(buf, si->target, len);
    buf[len] = '\\0';
    return len;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
