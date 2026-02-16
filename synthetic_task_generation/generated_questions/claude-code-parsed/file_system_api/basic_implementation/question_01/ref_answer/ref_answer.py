#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 1: File Descriptor Table

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
/* Initialize file descriptor table */
void fd_table_init(fd_table_t *table) {
    for (int i = 0; i < MAX_FD; i++) {
        table->entries[i].in_use = false;
        table->entries[i].path[0] = '\\0';
        table->entries[i].flags = 0;
        table->entries[i].offset = 0;
        table->entries[i].inode = -1;
    }
    table->num_open = 0;
}

/* Allocate new file descriptor for path with given flags.
 * Returns fd number (>=3 since 0,1,2 reserved), or -1 if table full.
 */
int fd_alloc(fd_table_t *table, const char *path, int flags, int inode) {
    /* Start from 3 since 0,1,2 are reserved for stdin, stdout, stderr */
    for (int i = 3; i < MAX_FD; i++) {
        if (!table->entries[i].in_use) {
            table->entries[i].in_use = true;
            strncpy(table->entries[i].path, path, MAX_PATH - 1);
            table->entries[i].path[MAX_PATH - 1] = '\\0';
            table->entries[i].flags = flags;
            table->entries[i].offset = 0;
            table->entries[i].inode = inode;
            table->num_open++;
            return i;
        }
    }
    return -1;  /* Table full */
}

/* Free file descriptor, returns 0 on success, -1 if fd invalid */
int fd_free(fd_table_t *table, int fd) {
    if (fd < 3 || fd >= MAX_FD || !table->entries[fd].in_use) {
        return -1;
    }
    table->entries[fd].in_use = false;
    table->entries[fd].path[0] = '\\0';
    table->entries[fd].flags = 0;
    table->entries[fd].offset = 0;
    table->entries[fd].inode = -1;
    table->num_open--;
    return 0;
}

/* Get entry for fd, returns NULL if invalid */
fd_entry_t* fd_get(fd_table_t *table, int fd) {
    if (fd < 0 || fd >= MAX_FD || !table->entries[fd].in_use) {
        return NULL;
    }
    return &table->entries[fd];
}

/* Check if fd is valid and open */
bool fd_is_valid(fd_table_t *table, int fd) {
    if (fd < 0 || fd >= MAX_FD) {
        return false;
    }
    return table->entries[fd].in_use;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
