#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 4: Extended Attributes Support

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void xattr_init(struct xattr_table *xt) {
    xt->count = 0;
    for (int i = 0; i < MAX_XATTRS; i++) {
        xt->attrs[i].valid = false;
    }
}

int xattr_set(struct xattr_table *xt, const char *name, const void *value, int len) {
    /* Check if exists, update */
    for (int i = 0; i < MAX_XATTRS; i++) {
        if (xt->attrs[i].valid && strcmp(xt->attrs[i].name, name) == 0) {
            memcpy(xt->attrs[i].value, value, len);
            xt->attrs[i].value_len = len;
            return 0;
        }
    }
    /* Find empty slot */
    for (int i = 0; i < MAX_XATTRS; i++) {
        if (!xt->attrs[i].valid) {
            strncpy(xt->attrs[i].name, name, MAX_NAME_LEN - 1);
            xt->attrs[i].name[MAX_NAME_LEN - 1] = '\\0';
            memcpy(xt->attrs[i].value, value, len);
            xt->attrs[i].value_len = len;
            xt->attrs[i].valid = true;
            xt->count++;
            return 0;
        }
    }
    return -1;
}

int xattr_get(struct xattr_table *xt, const char *name, void *value, int max_len) {
    for (int i = 0; i < MAX_XATTRS; i++) {
        if (xt->attrs[i].valid && strcmp(xt->attrs[i].name, name) == 0) {
            int len = xt->attrs[i].value_len;
            if (len > max_len) len = max_len;
            memcpy(value, xt->attrs[i].value, len);
            return xt->attrs[i].value_len;
        }
    }
    return -1;
}

int xattr_remove(struct xattr_table *xt, const char *name) {
    for (int i = 0; i < MAX_XATTRS; i++) {
        if (xt->attrs[i].valid && strcmp(xt->attrs[i].name, name) == 0) {
            xt->attrs[i].valid = false;
            xt->count--;
            return 0;
        }
    }
    return -1;
}

int xattr_list(struct xattr_table *xt, char *list, int list_size) {
    int pos = 0;
    for (int i = 0; i < MAX_XATTRS && pos < list_size - 1; i++) {
        if (xt->attrs[i].valid) {
            int len = strlen(xt->attrs[i].name);
            if (pos + len + 1 < list_size) {
                strcpy(list + pos, xt->attrs[i].name);
                pos += len;
                list[pos++] = '\\0';
            }
        }
    }
    return pos;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
