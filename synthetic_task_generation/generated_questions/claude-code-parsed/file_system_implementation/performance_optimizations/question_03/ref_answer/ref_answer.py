#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 3: Inode Cache

This file contains the reference implementation that passes all tests.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void icache_init(struct inode_cache *ic) {
    ic->hits = 0;
    ic->misses = 0;
    for (int i = 0; i < CACHE_SIZE; i++) {
        ic->entries[i].valid = 0;
        ic->entries[i].inum = 0;
        ic->entries[i].size = 0;
    }
}

struct cached_inode* icache_get(struct inode_cache *ic, uint32_t inum) {
    for (int i = 0; i < CACHE_SIZE; i++) {
        if (ic->entries[i].valid && ic->entries[i].inum == inum) {
            ic->hits++;
            return &ic->entries[i];
        }
    }
    ic->misses++;
    return NULL;
}

void icache_put(struct inode_cache *ic, uint32_t inum, uint32_t size) {
    /* Check if already cached */
    for (int i = 0; i < CACHE_SIZE; i++) {
        if (ic->entries[i].valid && ic->entries[i].inum == inum) {
            ic->entries[i].size = size;
            return;
        }
    }

    /* Find empty slot */
    for (int i = 0; i < CACHE_SIZE; i++) {
        if (!ic->entries[i].valid) {
            ic->entries[i].inum = inum;
            ic->entries[i].size = size;
            ic->entries[i].valid = 1;
            return;
        }
    }

    /* Cache full, replace first entry (simple eviction) */
    ic->entries[0].inum = inum;
    ic->entries[0].size = size;
    ic->entries[0].valid = 1;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
