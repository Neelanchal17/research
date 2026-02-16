#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 7: Open File Table

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
/* Initialize open file table */
void oft_init(open_file_table_t *table) {
    for (int i = 0; i < MAX_OPEN_FILES; i++) {
        table->entries[i].in_use = false;
        table->entries[i].inode = -1;
        table->entries[i].flags = 0;
        table->entries[i].offset = 0;
        table->entries[i].ref_count = 0;
    }
    table->num_open = 0;
}

/* Add new open file entry, returns index or -1 if full */
int oft_add(open_file_table_t *table, int inode, int flags) {
    for (int i = 0; i < MAX_OPEN_FILES; i++) {
        if (!table->entries[i].in_use) {
            table->entries[i].in_use = true;
            table->entries[i].inode = inode;
            table->entries[i].flags = flags;
            table->entries[i].offset = 0;
            table->entries[i].ref_count = 1;
            table->num_open++;
            return i;
        }
    }
    return -1;  /* Table full */
}

/* Get entry by index, returns NULL if invalid */
open_file_entry_t* oft_get(open_file_table_t *table, int index) {
    if (index < 0 || index >= MAX_OPEN_FILES) {
        return NULL;
    }
    if (!table->entries[index].in_use) {
        return NULL;
    }
    return &table->entries[index];
}

/* Increment reference count for entry */
void oft_ref(open_file_table_t *table, int index) {
    if (index >= 0 && index < MAX_OPEN_FILES && table->entries[index].in_use) {
        table->entries[index].ref_count++;
    }
}

/* Decrement reference count, remove if zero. Returns new count or -1 on error */
int oft_unref(open_file_table_t *table, int index) {
    if (index < 0 || index >= MAX_OPEN_FILES || !table->entries[index].in_use) {
        return -1;
    }

    table->entries[index].ref_count--;
    int new_count = table->entries[index].ref_count;

    if (new_count <= 0) {
        table->entries[index].in_use = false;
        table->entries[index].inode = -1;
        table->entries[index].flags = 0;
        table->entries[index].offset = 0;
        table->entries[index].ref_count = 0;
        table->num_open--;
        return 0;
    }

    return new_count;
}

/* Find entry by inode number, returns index or -1 if not found */
int oft_find_by_inode(open_file_table_t *table, int inode) {
    for (int i = 0; i < MAX_OPEN_FILES; i++) {
        if (table->entries[i].in_use && table->entries[i].inode == inode) {
            return i;
        }
    }
    return -1;
}

/* Get total number of open files */
int oft_count(open_file_table_t *table) {
    return table->num_open;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
