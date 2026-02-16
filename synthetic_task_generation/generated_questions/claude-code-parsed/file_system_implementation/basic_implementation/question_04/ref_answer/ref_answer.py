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
void dir_init(struct directory* dir) {
    dir->count = 0;
    memset(dir->entries, 0, sizeof(dir->entries));
}

int dir_add_entry(struct directory* dir, const char* name, uint32_t inode) {
    if (dir->count >= MAX_ENTRIES) return -1;
    if (strlen(name) >= MAX_NAME_LEN) return -1;

    // Check if name already exists
    for (int i = 0; i < dir->count; i++) {
        if (strcmp(dir->entries[i].name, name) == 0) return -1;
    }

    strncpy(dir->entries[dir->count].name, name, MAX_NAME_LEN - 1);
    dir->entries[dir->count].name[MAX_NAME_LEN - 1] = '\\0';
    dir->entries[dir->count].inode = inode;
    dir->count++;
    return 0;
}

int dir_remove_entry(struct directory* dir, const char* name) {
    for (int i = 0; i < dir->count; i++) {
        if (strcmp(dir->entries[i].name, name) == 0) {
            // Shift remaining entries
            for (int j = i; j < dir->count - 1; j++) {
                dir->entries[j] = dir->entries[j + 1];
            }
            dir->count--;
            return 0;
        }
    }
    return -1;
}

uint32_t dir_lookup(struct directory* dir, const char* name) {
    for (int i = 0; i < dir->count; i++) {
        if (strcmp(dir->entries[i].name, name) == 0) {
            return dir->entries[i].inode;
        }
    }
    return 0;
}

int dir_get_count(struct directory* dir) {
    return dir->count;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
