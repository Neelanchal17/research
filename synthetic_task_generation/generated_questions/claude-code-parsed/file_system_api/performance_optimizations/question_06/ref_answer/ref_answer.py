#!/usr/bin/env python3
"""
Reference answer for: Performance Optimizations Question 6: Path Component Cache

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void pc_init(struct path_cache *pc) {
    memset(pc, 0, sizeof(*pc));
    pc->count = 0;
    pc->hits = 0;
    pc->misses = 0;
}

int pc_resolve(struct path_cache *pc, const char *path) {
    for (int i = 0; i < pc->count; i++) {
        if (pc->entries[i].valid && strcmp(pc->entries[i].path, path) == 0) {
            pc->hits++;
            if (pc->entries[i].negative) {
                return -1;  /* Negative cache entry */
            }
            return pc->entries[i].inode;
        }
    }
    pc->misses++;
    return 0;  /* Not found in cache */
}

void pc_insert(struct path_cache *pc, const char *path, int inode) {
    /* Check if already exists */
    for (int i = 0; i < pc->count; i++) {
        if (pc->entries[i].valid && strcmp(pc->entries[i].path, path) == 0) {
            pc->entries[i].inode = inode;
            pc->entries[i].negative = 0;
            return;
        }
    }
    /* Add new entry */
    if (pc->count < MAX_CACHE_ENTRIES) {
        strncpy(pc->entries[pc->count].path, path, MAX_PATH_LEN - 1);
        pc->entries[pc->count].path[MAX_PATH_LEN - 1] = '\\0';
        pc->entries[pc->count].inode = inode;
        pc->entries[pc->count].valid = 1;
        pc->entries[pc->count].negative = 0;
        pc->count++;
    }
}

void pc_insert_negative(struct path_cache *pc, const char *path) {
    /* Check if already exists */
    for (int i = 0; i < pc->count; i++) {
        if (pc->entries[i].valid && strcmp(pc->entries[i].path, path) == 0) {
            pc->entries[i].negative = 1;
            pc->entries[i].inode = -1;
            return;
        }
    }
    /* Add new negative entry */
    if (pc->count < MAX_CACHE_ENTRIES) {
        strncpy(pc->entries[pc->count].path, path, MAX_PATH_LEN - 1);
        pc->entries[pc->count].path[MAX_PATH_LEN - 1] = '\\0';
        pc->entries[pc->count].inode = -1;
        pc->entries[pc->count].valid = 1;
        pc->entries[pc->count].negative = 1;
        pc->count++;
    }
}

void pc_invalidate_prefix(struct path_cache *pc, const char *prefix) {
    size_t prefix_len = strlen(prefix);
    for (int i = 0; i < pc->count; i++) {
        if (pc->entries[i].valid &&
            strncmp(pc->entries[i].path, prefix, prefix_len) == 0) {
            pc->entries[i].valid = 0;
        }
    }
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
