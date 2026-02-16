#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 2: Directory Lookup Optimization

This file contains the reference implementation that passes all tests.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
uint32_t fast_hash(const char *name) {
    uint32_t hash = 5381;
    while (*name) {
        hash = ((hash << 5) + hash) + (unsigned char)*name;
        name++;
    }
    return hash % HASH_BUCKETS;
}

void fast_dir_init(struct fast_directory *dir) {
    dir->count = 0;
    for (int i = 0; i < HASH_BUCKETS; i++) {
        dir->buckets[i] = -1;
    }
    for (int i = 0; i < MAX_ENTRIES; i++) {
        dir->entries[i].next = -1;
        dir->entries[i].inode = 0;
    }
}

int fast_dir_add(struct fast_directory *dir, const char *name, uint32_t inode) {
    if (dir->count >= MAX_ENTRIES) return -1;

    uint32_t bucket = fast_hash(name);

    /* Check if already exists */
    int idx = dir->buckets[bucket];
    while (idx >= 0) {
        if (strcmp(dir->entries[idx].name, name) == 0) {
            dir->entries[idx].inode = inode;
            return 0;
        }
        idx = dir->entries[idx].next;
    }

    /* Find free slot */
    for (int i = 0; i < MAX_ENTRIES; i++) {
        if (dir->entries[i].inode == 0 && dir->entries[i].name[0] == '\\0') {
            strncpy(dir->entries[i].name, name, MAX_NAME_LEN - 1);
            dir->entries[i].name[MAX_NAME_LEN - 1] = '\\0';
            dir->entries[i].inode = inode;
            dir->entries[i].next = dir->buckets[bucket];
            dir->buckets[bucket] = i;
            dir->count++;
            return 0;
        }
    }
    return -1;
}

uint32_t fast_dir_lookup(struct fast_directory *dir, const char *name) {
    uint32_t bucket = fast_hash(name);
    int idx = dir->buckets[bucket];

    while (idx >= 0) {
        if (strcmp(dir->entries[idx].name, name) == 0) {
            return dir->entries[idx].inode;
        }
        idx = dir->entries[idx].next;
    }
    return 0;  /* Not found */
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
