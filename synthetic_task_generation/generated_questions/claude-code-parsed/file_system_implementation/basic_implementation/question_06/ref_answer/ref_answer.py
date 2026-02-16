#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 6: Directory Entry Management

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void dir_init(struct directory *dir) {
    memset(dir, 0, sizeof(struct directory));
    dir->count = 0;
}

int dir_add(struct directory *dir, const char *name, uint32_t inode) {
    if (dir->count >= MAX_ENTRIES) return -1;
    if (strlen(name) >= MAX_NAME_LEN) return -1;

    for (int i = 0; i < MAX_ENTRIES; i++) {
        if (!dir->entries[i].valid) {
            strncpy(dir->entries[i].name, name, MAX_NAME_LEN - 1);
            dir->entries[i].name[MAX_NAME_LEN - 1] = '\\0';
            dir->entries[i].inode = inode;
            dir->entries[i].valid = true;
            dir->count++;
            return 0;
        }
    }
    return -1;
}

int dir_remove(struct directory *dir, const char *name) {
    for (int i = 0; i < MAX_ENTRIES; i++) {
        if (dir->entries[i].valid &&
            strcmp(dir->entries[i].name, name) == 0) {
            dir->entries[i].valid = false;
            dir->count--;
            return 0;
        }
    }
    return -1;
}

int dir_lookup(struct directory *dir, const char *name) {
    for (int i = 0; i < MAX_ENTRIES; i++) {
        if (dir->entries[i].valid &&
            strcmp(dir->entries[i].name, name) == 0) {
            return dir->entries[i].inode;
        }
    }
    return -1;
}

int dir_count(struct directory *dir) {
    return dir->count;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
