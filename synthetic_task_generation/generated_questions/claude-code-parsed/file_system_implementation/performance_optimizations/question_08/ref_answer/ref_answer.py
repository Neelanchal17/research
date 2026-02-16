#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 8: Path Lookup Caching

This file contains the reference implementation that passes all tests.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void dcache_init(struct dentry_cache *dc) {
    dc->count = 0;
    dc->hits = 0;
    dc->misses = 0;
    for (int i = 0; i < CACHE_SIZE; i++) {
        dc->entries[i].valid = false;
        dc->entries[i].negative = false;
        dc->entries[i].name[0] = '\\0';
    }
}

void dcache_insert(struct dentry_cache *dc, const char *name, uint32_t parent, uint32_t inum) {
    /* Check if already exists */
    for (int i = 0; i < CACHE_SIZE; i++) {
        if (dc->entries[i].valid &&
            dc->entries[i].parent_inum == parent &&
            strcmp(dc->entries[i].name, name) == 0) {
            dc->entries[i].inum = inum;
            dc->entries[i].negative = false;
            return;
        }
    }

    /* Find empty slot */
    for (int i = 0; i < CACHE_SIZE; i++) {
        if (!dc->entries[i].valid) {
            strncpy(dc->entries[i].name, name, MAX_NAME - 1);
            dc->entries[i].name[MAX_NAME - 1] = '\\0';
            dc->entries[i].parent_inum = parent;
            dc->entries[i].inum = inum;
            dc->entries[i].valid = true;
            dc->entries[i].negative = false;
            dc->count++;
            return;
        }
    }
}

void dcache_insert_negative(struct dentry_cache *dc, const char *name, uint32_t parent) {
    /* Check if already exists */
    for (int i = 0; i < CACHE_SIZE; i++) {
        if (dc->entries[i].valid &&
            dc->entries[i].parent_inum == parent &&
            strcmp(dc->entries[i].name, name) == 0) {
            dc->entries[i].negative = true;
            dc->entries[i].inum = 0;
            return;
        }
    }

    /* Find empty slot */
    for (int i = 0; i < CACHE_SIZE; i++) {
        if (!dc->entries[i].valid) {
            strncpy(dc->entries[i].name, name, MAX_NAME - 1);
            dc->entries[i].name[MAX_NAME - 1] = '\\0';
            dc->entries[i].parent_inum = parent;
            dc->entries[i].inum = 0;
            dc->entries[i].valid = true;
            dc->entries[i].negative = true;
            dc->count++;
            return;
        }
    }
}

uint32_t dcache_lookup(struct dentry_cache *dc, const char *name, uint32_t parent) {
    for (int i = 0; i < CACHE_SIZE; i++) {
        if (dc->entries[i].valid &&
            dc->entries[i].parent_inum == parent &&
            strcmp(dc->entries[i].name, name) == 0) {
            if (dc->entries[i].negative) {
                return 0;
            }
            dc->hits++;
            return dc->entries[i].inum;
        }
    }
    dc->misses++;
    return 0;
}

bool dcache_is_negative(struct dentry_cache *dc, const char *name, uint32_t parent) {
    for (int i = 0; i < CACHE_SIZE; i++) {
        if (dc->entries[i].valid &&
            dc->entries[i].parent_inum == parent &&
            strcmp(dc->entries[i].name, name) == 0) {
            return dc->entries[i].negative;
        }
    }
    return false;
}

void dcache_invalidate(struct dentry_cache *dc, const char *name, uint32_t parent) {
    for (int i = 0; i < CACHE_SIZE; i++) {
        if (dc->entries[i].valid &&
            dc->entries[i].parent_inum == parent &&
            strcmp(dc->entries[i].name, name) == 0) {
            dc->entries[i].valid = false;
            dc->count--;
            return;
        }
    }
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
