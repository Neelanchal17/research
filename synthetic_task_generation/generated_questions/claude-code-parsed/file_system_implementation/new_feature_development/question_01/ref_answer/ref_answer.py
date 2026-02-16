#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 1: Extended Attributes Support

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void xattr_init(struct inode_xattr *ix, uint32_t inum) {
    ix->inum = inum;
    ix->count = 0;
    for (int i = 0; i < MAX_XATTRS; i++) {
        ix->attrs[i].valid = 0;
    }
}

int xattr_set(struct inode_xattr *ix, const char *name, const char *value, int len) {
    /* Check if attribute already exists */
    for (int i = 0; i < MAX_XATTRS; i++) {
        if (ix->attrs[i].valid && strcmp(ix->attrs[i].name, name) == 0) {
            memcpy(ix->attrs[i].value, value, len);
            ix->attrs[i].value_len = len;
            return 0;
        }
    }

    /* Find empty slot */
    for (int i = 0; i < MAX_XATTRS; i++) {
        if (!ix->attrs[i].valid) {
            strncpy(ix->attrs[i].name, name, MAX_XATTR_NAME - 1);
            ix->attrs[i].name[MAX_XATTR_NAME - 1] = '\\0';
            memcpy(ix->attrs[i].value, value, len);
            ix->attrs[i].value_len = len;
            ix->attrs[i].valid = 1;
            ix->count++;
            return 0;
        }
    }
    return -1;  /* No space */
}

int xattr_get(struct inode_xattr *ix, const char *name, char *buf, int buflen) {
    for (int i = 0; i < MAX_XATTRS; i++) {
        if (ix->attrs[i].valid && strcmp(ix->attrs[i].name, name) == 0) {
            int len = ix->attrs[i].value_len;
            if (len > buflen) len = buflen;
            memcpy(buf, ix->attrs[i].value, len);
            return ix->attrs[i].value_len;
        }
    }
    return -1;  /* Not found */
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
