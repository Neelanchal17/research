#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 2: Extended Attributes (xattr) Support

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
```c
#include <string.h>

/* Find or create file entry for inode */
static file_xattrs_t* find_or_create_file(xattr_system_t *xs, int inode) {
    /* Look for existing */
    for (int i = 0; i < xs->file_count; i++) {
        if (xs->files[i].inode == inode) {
            return &xs->files[i];
        }
    }
    /* Create new */
    if (xs->file_count >= MAX_FILES) return NULL;
    file_xattrs_t *f = &xs->files[xs->file_count++];
    f->inode = inode;
    f->count = 0;
    memset(f->attrs, 0, sizeof(f->attrs));
    return f;
}

static file_xattrs_t* find_file(xattr_system_t *xs, int inode) {
    for (int i = 0; i < xs->file_count; i++) {
        if (xs->files[i].inode == inode) {
            return &xs->files[i];
        }
    }
    return NULL;
}

/* Initialize xattr system */
void xattr_init(xattr_system_t *xs) {
    memset(xs, 0, sizeof(xattr_system_t));
}

/* Set extended attribute */
int xattr_set(xattr_system_t *xs, int inode, const char *name,
              const void *value, size_t size) {
    if (size > MAX_XATTR_VALUE) return -1;

    file_xattrs_t *f = find_or_create_file(xs, inode);
    if (!f) return -1;

    /* Look for existing attr to update */
    for (int i = 0; i < MAX_XATTRS; i++) {
        if (f->attrs[i].in_use && strcmp(f->attrs[i].name, name) == 0) {
            memcpy(f->attrs[i].value, value, size);
            f->attrs[i].value_len = size;
            return 0;
        }
    }

    /* Create new attr */
    for (int i = 0; i < MAX_XATTRS; i++) {
        if (!f->attrs[i].in_use) {
            strncpy(f->attrs[i].name, name, MAX_XATTR_NAME - 1);
            f->attrs[i].name[MAX_XATTR_NAME - 1] = '\\0';
            memcpy(f->attrs[i].value, value, size);
            f->attrs[i].value_len = size;
            f->attrs[i].in_use = true;
            f->count++;
            return 0;
        }
    }
    return -1;
}

/* Get extended attribute value */
ssize_t xattr_get(xattr_system_t *xs, int inode, const char *name,
                  void *value, size_t size) {
    file_xattrs_t *f = find_file(xs, inode);
    if (!f) return -1;

    for (int i = 0; i < MAX_XATTRS; i++) {
        if (f->attrs[i].in_use && strcmp(f->attrs[i].name, name) == 0) {
            size_t copy_len = f->attrs[i].value_len;
            if (copy_len > size) copy_len = size;
            memcpy(value, f->attrs[i].value, copy_len);
            return f->attrs[i].value_len;
        }
    }
    return -1;
}

/* Remove extended attribute */
int xattr_remove(xattr_system_t *xs, int inode, const char *name) {
    file_xattrs_t *f = find_file(xs, inode);
    if (!f) return -1;

    for (int i = 0; i < MAX_XATTRS; i++) {
        if (f->attrs[i].in_use && strcmp(f->attrs[i].name, name) == 0) {
            f->attrs[i].in_use = false;
            f->count--;
            return 0;
        }
    }
    return -1;
}

/* List all attribute names for a file */
ssize_t xattr_list(xattr_system_t *xs, int inode, char *list, size_t size) {
    file_xattrs_t *f = find_file(xs, inode);
    if (!f) return 0;

    size_t total = 0;
    size_t pos = 0;
    for (int i = 0; i < MAX_XATTRS; i++) {
        if (f->attrs[i].in_use) {
            size_t name_len = strlen(f->attrs[i].name) + 1;
            total += name_len;
            if (pos + name_len <= size) {
                memcpy(list + pos, f->attrs[i].name, name_len);
                pos += name_len;
            }
        }
    }
    return total;
}

/* Get count of attributes on file */
int xattr_count(xattr_system_t *xs, int inode) {
    file_xattrs_t *f = find_file(xs, inode);
    return f ? f->count : 0;
}
```
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
