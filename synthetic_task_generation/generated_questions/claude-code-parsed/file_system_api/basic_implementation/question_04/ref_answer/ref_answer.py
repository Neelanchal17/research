#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 4: Directory Entry Management

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
/* Initialize empty directory with parent inode */
void dir_init(directory_t *dir, uint32_t parent_inode) {
    for (int i = 0; i < MAX_DIR_ENTRIES; i++) {
        dir->entries[i].in_use = false;
        dir->entries[i].name[0] = '\\0';
        dir->entries[i].inode = 0;
        dir->entries[i].type = 0;
    }
    dir->count = 0;
    dir->parent_inode = parent_inode;
}

/* Add entry to directory, returns 0 on success, -1 if exists or full */
int dir_add(directory_t *dir, const char *name, uint32_t inode, uint8_t type) {
    /* Check if name already exists */
    for (int i = 0; i < MAX_DIR_ENTRIES; i++) {
        if (dir->entries[i].in_use && strcmp(dir->entries[i].name, name) == 0) {
            return -1;  /* Already exists */
        }
    }

    /* Find empty slot */
    for (int i = 0; i < MAX_DIR_ENTRIES; i++) {
        if (!dir->entries[i].in_use) {
            strncpy(dir->entries[i].name, name, MAX_NAME_LEN);
            dir->entries[i].name[MAX_NAME_LEN] = '\\0';
            dir->entries[i].inode = inode;
            dir->entries[i].type = type;
            dir->entries[i].in_use = true;
            dir->count++;
            return 0;
        }
    }

    return -1;  /* Directory full */
}

/* Remove entry by name, returns 0 on success, -1 if not found */
int dir_remove(directory_t *dir, const char *name) {
    for (int i = 0; i < MAX_DIR_ENTRIES; i++) {
        if (dir->entries[i].in_use && strcmp(dir->entries[i].name, name) == 0) {
            dir->entries[i].in_use = false;
            dir->entries[i].name[0] = '\\0';
            dir->entries[i].inode = 0;
            dir->entries[i].type = 0;
            dir->count--;
            return 0;
        }
    }
    return -1;  /* Not found */
}

/* Lookup entry by name, returns inode or -1 if not found */
int dir_lookup(directory_t *dir, const char *name) {
    for (int i = 0; i < MAX_DIR_ENTRIES; i++) {
        if (dir->entries[i].in_use && strcmp(dir->entries[i].name, name) == 0) {
            return (int)dir->entries[i].inode;
        }
    }
    return -1;  /* Not found */
}

/* Get entry type by name, returns type or 0 if not found */
uint8_t dir_get_type(directory_t *dir, const char *name) {
    for (int i = 0; i < MAX_DIR_ENTRIES; i++) {
        if (dir->entries[i].in_use && strcmp(dir->entries[i].name, name) == 0) {
            return dir->entries[i].type;
        }
    }
    return 0;  /* Not found */
}

/* Check if directory is empty (only . and ..) */
bool dir_is_empty(directory_t *dir) {
    return dir->count == 0;
}

/* Get number of entries (excluding . and ..) */
int dir_count(directory_t *dir) {
    return dir->count;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
