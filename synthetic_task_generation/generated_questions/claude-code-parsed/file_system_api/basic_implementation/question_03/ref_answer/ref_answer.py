#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 3: Inode Operations

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
/* Initialize inode table */
void inode_table_init(inode_table_t *table) {
    for (int i = 0; i < MAX_INODES; i++) {
        table->inodes[i].in_use = false;
        table->inodes[i].mode = 0;
        table->inodes[i].uid = 0;
        table->inodes[i].gid = 0;
        table->inodes[i].size = 0;
        table->inodes[i].atime = 0;
        table->inodes[i].mtime = 0;
        table->inodes[i].ctime = 0;
        table->inodes[i].nlinks = 0;
        for (int j = 0; j < DIRECT_BLOCKS; j++) {
            table->inodes[i].blocks[j] = 0;
        }
    }
    table->num_used = 0;
}

/* Allocate new inode, returns inode number or -1 if full */
int inode_alloc(inode_table_t *table, uint32_t mode) {
    for (int i = 0; i < MAX_INODES; i++) {
        if (!table->inodes[i].in_use) {
            table->inodes[i].in_use = true;
            table->inodes[i].mode = mode;
            table->inodes[i].uid = 0;
            table->inodes[i].gid = 0;
            table->inodes[i].size = 0;
            table->inodes[i].nlinks = 1;  /* Initial link count is 1 */
            table->inodes[i].atime = time(NULL);
            table->inodes[i].mtime = time(NULL);
            table->inodes[i].ctime = time(NULL);
            for (int j = 0; j < DIRECT_BLOCKS; j++) {
                table->inodes[i].blocks[j] = 0;
            }
            table->num_used++;
            return i;
        }
    }
    return -1;  /* Table full */
}

/* Free inode, returns 0 on success, -1 on error */
int inode_free(inode_table_t *table, int inum) {
    if (inum < 0 || inum >= MAX_INODES || !table->inodes[inum].in_use) {
        return -1;
    }
    table->inodes[inum].in_use = false;
    table->inodes[inum].mode = 0;
    table->inodes[inum].nlinks = 0;
    table->num_used--;
    return 0;
}

/* Get inode by number, returns NULL if invalid */
inode_t* inode_get(inode_table_t *table, int inum) {
    if (inum < 0 || inum >= MAX_INODES) {
        return NULL;
    }
    if (!table->inodes[inum].in_use) {
        return NULL;
    }
    return &table->inodes[inum];
}

/* Update inode access time */
void inode_touch_atime(inode_t *inode) {
    inode->atime = time(NULL);
}

/* Update inode modification time (also updates ctime) */
void inode_touch_mtime(inode_t *inode) {
    time_t now = time(NULL);
    inode->mtime = now;
    inode->ctime = now;
}

/* Increment link count */
void inode_link(inode_t *inode) {
    inode->nlinks++;
}

/* Decrement link count, returns new count */
int inode_unlink(inode_t *inode) {
    if (inode->nlinks > 0) {
        inode->nlinks--;
    }
    return inode->nlinks;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
