#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 11: Directory Hash Index

This file contains the reference implementation that passes all tests.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void hd_init(struct hash_dir *hd) {
    memset(hd->entries, 0, sizeof(hd->entries));
    for (int i = 0; i < HASH_BUCKETS; i++) {
        hd->buckets[i] = -1;  /* Empty bucket */
    }
    hd->entry_count = 0;
    hd->comparisons = 0;
    hd->lookups = 0;
}

uint32_t hd_hash(const char *name) {
    uint32_t hash = 0;
    while (*name) {
        hash = hash * 31 + (unsigned char)*name;
        name++;
    }
    return hash % HASH_BUCKETS;
}

int hd_insert(struct hash_dir *hd, const char *name, uint32_t inum) {
    if (hd->entry_count >= MAX_ENTRIES) return -1;

    uint32_t bucket = hd_hash(name);
    int idx = hd->entry_count++;

    strncpy(hd->entries[idx].name, name, MAX_NAME - 1);
    hd->entries[idx].name[MAX_NAME - 1] = '\\0';
    hd->entries[idx].inum = inum;

    /* Add to front of bucket chain */
    hd->entries[idx].next = hd->buckets[bucket];
    hd->buckets[bucket] = idx;

    return 0;
}

int hd_lookup(struct hash_dir *hd, const char *name) {
    hd->lookups++;

    uint32_t bucket = hd_hash(name);
    int idx = hd->buckets[bucket];

    while (idx >= 0) {
        hd->comparisons++;
        if (strncmp(hd->entries[idx].name, name, MAX_NAME) == 0) {
            return hd->entries[idx].inum;
        }
        idx = hd->entries[idx].next;
    }

    return -1;  /* Not found */
}

double hd_avg_comparisons(struct hash_dir *hd) {
    if (hd->lookups == 0) return 0.0;
    return (double)hd->comparisons / hd->lookups;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
