#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 8: Directory Indexing

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void idx_init(struct dir_index *idx) {
    idx->total_entries = 0;
    for (int i = 0; i < HASH_BUCKETS; i++) {
        idx->buckets[i].count = 0;
        for (int j = 0; j < MAX_ENTRIES_PER_BUCKET; j++) {
            idx->buckets[i].entries[j].valid = false;
        }
    }
}

uint32_t idx_hash(const char *name) {
    uint32_t hash = 5381;
    while (*name) {
        hash = ((hash << 5) + hash) + (unsigned char)*name;
        name++;
    }
    return hash % HASH_BUCKETS;
}

int idx_insert(struct dir_index *idx, const char *name, uint32_t inode) {
    uint32_t bucket = idx_hash(name);
    struct dir_bucket *b = &idx->buckets[bucket];

    /* Check if already exists */
    for (int i = 0; i < MAX_ENTRIES_PER_BUCKET; i++) {
        if (b->entries[i].valid && strcmp(b->entries[i].name, name) == 0) {
            b->entries[i].inode = inode;
            return 0;
        }
    }

    /* Find empty slot */
    for (int i = 0; i < MAX_ENTRIES_PER_BUCKET; i++) {
        if (!b->entries[i].valid) {
            strncpy(b->entries[i].name, name, MAX_NAME_LEN - 1);
            b->entries[i].name[MAX_NAME_LEN - 1] = '\\0';
            b->entries[i].inode = inode;
            b->entries[i].valid = true;
            b->count++;
            idx->total_entries++;
            return 0;
        }
    }
    return -1;  /* Bucket full */
}

int idx_lookup(struct dir_index *idx, const char *name) {
    uint32_t bucket = idx_hash(name);
    struct dir_bucket *b = &idx->buckets[bucket];

    for (int i = 0; i < MAX_ENTRIES_PER_BUCKET; i++) {
        if (b->entries[i].valid && strcmp(b->entries[i].name, name) == 0) {
            return b->entries[i].inode;
        }
    }
    return -1;
}

int idx_remove(struct dir_index *idx, const char *name) {
    uint32_t bucket = idx_hash(name);
    struct dir_bucket *b = &idx->buckets[bucket];

    for (int i = 0; i < MAX_ENTRIES_PER_BUCKET; i++) {
        if (b->entries[i].valid && strcmp(b->entries[i].name, name) == 0) {
            b->entries[i].valid = false;
            b->count--;
            idx->total_entries--;
            return 0;
        }
    }
    return -1;
}

int idx_count(struct dir_index *idx) {
    return idx->total_entries;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
