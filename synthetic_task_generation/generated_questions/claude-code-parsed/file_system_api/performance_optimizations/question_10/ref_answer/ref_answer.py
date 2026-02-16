#!/usr/bin/env python3
"""
Reference answer for: Performance Optimizations Question 10: File Attribute Cache

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void sc_init(struct stat_cache *sc) {
    sc->count = 0;
    sc->hits = 0;
    sc->misses = 0;
    for (int i = 0; i < MAX_STAT_CACHE; i++) {
        sc->entries[i].valid = 0;
        sc->entries[i].negative = 0;
    }
}

/* Find an entry by path */
static int sc_find(struct stat_cache *sc, const char *path) {
    for (int i = 0; i < sc->count; i++) {
        if (sc->entries[i].valid && strcmp(sc->entries[i].path, path) == 0) {
            return i;
        }
    }
    return -1;
}

int sc_stat(struct stat_cache *sc, const char *path, uint64_t *size, uint64_t *mtime) {
    int idx = sc_find(sc, path);
    if (idx >= 0) {
        /* Cache hit */
        sc->hits++;
        if (sc->entries[idx].negative) {
            return -1;  /* Cached negative entry */
        }
        *size = sc->entries[idx].size;
        *mtime = sc->entries[idx].mtime;
        return 0;
    }

    /* Cache miss */
    sc->misses++;
    return -1;  /* Not in cache, caller should do actual stat */
}

void sc_update(struct stat_cache *sc, const char *path, uint64_t size, uint64_t mtime) {
    int idx = sc_find(sc, path);
    if (idx >= 0) {
        /* Update existing entry */
        sc->entries[idx].size = size;
        sc->entries[idx].mtime = mtime;
        sc->entries[idx].negative = 0;
        return;
    }

    /* Add new entry */
    if (sc->count < MAX_STAT_CACHE) {
        idx = sc->count++;
    } else {
        /* Cache full, evict oldest (simple FIFO) */
        idx = 0;
    }

    strncpy(sc->entries[idx].path, path, 255);
    sc->entries[idx].path[255] = '\\0';
    sc->entries[idx].size = size;
    sc->entries[idx].mtime = mtime;
    sc->entries[idx].valid = 1;
    sc->entries[idx].negative = 0;
}

void sc_invalidate(struct stat_cache *sc, const char *path) {
    int idx = sc_find(sc, path);
    if (idx >= 0) {
        sc->entries[idx].valid = 0;
    }
}

float sc_hit_rate(struct stat_cache *sc) {
    int total = sc->hits + sc->misses;
    if (total == 0) {
        return 0.0f;
    }
    return (float)sc->hits / (float)total;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
