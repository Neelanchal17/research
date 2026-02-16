#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Performance Optimization - Question 07
"""

REFERENCE_IMPLEMENTATION = '''
void fcache_init(FreqCache *cache, int size) {
    cache->size = size;
    cache->count = 0;
    cache->hits = 0;
    cache->total = 0;
    cache->pages = (int *)malloc(size * sizeof(int));
    cache->frequency = (int *)calloc(size, sizeof(int));
    cache->data = (char **)malloc(size * sizeof(char *));
    for (int i = 0; i < size; i++) {
        cache->pages[i] = -1;
        cache->data[i] = (char *)malloc(64);
    }
}

bool fcache_read(FreqCache *cache, int page, char *out_data) {
    cache->total++;
    for (int i = 0; i < cache->count; i++) {
        if (cache->pages[i] == page) {
            cache->frequency[i]++;
            cache->hits++;
            strcpy(out_data, cache->data[i]);
            return true;
        }
    }
    return false;
}

void fcache_insert(FreqCache *cache, int page, const char *data) {
    // Check if already in cache
    for (int i = 0; i < cache->count; i++) {
        if (cache->pages[i] == page) {
            cache->frequency[i]++;
            strcpy(cache->data[i], data);
            return;
        }
    }

    // Evict if full
    if (cache->count >= cache->size) {
        // Find LFU entry
        int min_idx = 0;
        for (int i = 1; i < cache->count; i++) {
            if (cache->frequency[i] < cache->frequency[min_idx]) {
                min_idx = i;
            }
        }
        // Replace it
        cache->pages[min_idx] = page;
        cache->frequency[min_idx] = 1;
        strcpy(cache->data[min_idx], data);
        return;
    }

    // Add new entry
    cache->pages[cache->count] = page;
    cache->frequency[cache->count] = 1;
    strcpy(cache->data[cache->count], data);
    cache->count++;
}

void fcache_invalidate(FreqCache *cache, int page) {
    for (int i = 0; i < cache->count; i++) {
        if (cache->pages[i] == page) {
            // Shift remaining entries
            for (int j = i; j < cache->count - 1; j++) {
                cache->pages[j] = cache->pages[j + 1];
                cache->frequency[j] = cache->frequency[j + 1];
                strcpy(cache->data[j], cache->data[j + 1]);
            }
            cache->count--;
            return;
        }
    }
}

double fcache_get_hit_rate(FreqCache *cache) {
    if (cache->total == 0) return 0.0;
    return (double)cache->hits / cache->total;
}

void fcache_destroy(FreqCache *cache) {
    if (cache->pages) free(cache->pages);
    if (cache->frequency) free(cache->frequency);
    if (cache->data) {
        for (int i = 0; i < cache->size; i++) {
            if (cache->data[i]) free(cache->data[i]);
        }
        free(cache->data);
    }
}
'''

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
