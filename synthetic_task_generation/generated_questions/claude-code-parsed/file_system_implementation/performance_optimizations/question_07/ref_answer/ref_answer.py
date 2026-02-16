#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 7: Metadata Prefetching

This file contains the reference implementation that passes all tests.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void prefetch_init(struct prefetch_cache *pc) {
    pc->hits = 0;
    pc->misses = 0;
    pc->prefetch_count = 0;
    for (int i = 0; i < CACHE_SIZE; i++) {
        pc->entries[i].valid = false;
        pc->entries[i].prefetched = false;
    }
}

void prefetch_load(struct prefetch_cache *pc, uint32_t inum, uint32_t parent,
                   uint32_t *children, int count) {
    /* Load parent entry */
    for (int i = 0; i < CACHE_SIZE; i++) {
        if (!pc->entries[i].valid) {
            pc->entries[i].inum = inum;
            pc->entries[i].parent = parent;
            pc->entries[i].child_count = count;
            for (int j = 0; j < count && j < MAX_CHILDREN; j++) {
                pc->entries[i].children[j] = children[j];
            }
            pc->entries[i].valid = true;
            pc->entries[i].prefetched = false;
            break;
        }
    }

    /* Prefetch children */
    for (int c = 0; c < count; c++) {
        for (int i = 0; i < CACHE_SIZE; i++) {
            if (!pc->entries[i].valid) {
                pc->entries[i].inum = children[c];
                pc->entries[i].parent = inum;
                pc->entries[i].child_count = 0;
                pc->entries[i].valid = true;
                pc->entries[i].prefetched = true;
                pc->prefetch_count++;
                break;
            }
        }
    }
}

struct inode_entry* prefetch_get(struct prefetch_cache *pc, uint32_t inum) {
    for (int i = 0; i < CACHE_SIZE; i++) {
        if (pc->entries[i].valid && pc->entries[i].inum == inum) {
            return &pc->entries[i];
        }
    }
    return NULL;
}

void prefetch_access(struct prefetch_cache *pc, uint32_t inum) {
    struct inode_entry *e = prefetch_get(pc, inum);
    if (e != NULL) {
        pc->hits++;
    } else {
        pc->misses++;
    }
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
