#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 4: Directory Entry Caching

This file contains the reference implementation that passes all tests.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
static unsigned int hash_name(const char *name, uint32_t parent) {
    unsigned int hash = parent;
    while (*name) {
        hash = hash * 31 + (unsigned char)*name;
        name++;
    }
    return hash % CACHE_SIZE;
}

void dc_init(struct dir_cache *dc) {
    memset(dc->entries, 0, sizeof(dc->entries));
    dc->hits = 0;
    dc->misses = 0;
}

void dc_insert(struct dir_cache *dc, const char *name, uint32_t parent, uint32_t inum) {
    unsigned int slot = hash_name(name, parent);

    strncpy(dc->entries[slot].name, name, MAX_NAME - 1);
    dc->entries[slot].name[MAX_NAME - 1] = '\\0';
    dc->entries[slot].parent_inum = parent;
    dc->entries[slot].inum = inum;
    dc->entries[slot].valid = 1;
}

int dc_lookup(struct dir_cache *dc, const char *name, uint32_t parent) {
    unsigned int slot = hash_name(name, parent);

    if (dc->entries[slot].valid &&
        dc->entries[slot].parent_inum == parent &&
        strncmp(dc->entries[slot].name, name, MAX_NAME) == 0) {
        dc->hits++;
        return dc->entries[slot].inum;
    }

    dc->misses++;
    return -1;
}

double dc_hit_rate(struct dir_cache *dc) {
    int total = dc->hits + dc->misses;
    if (total == 0) return 0.0;
    return (double)dc->hits / total;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
