#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Performance Optimization - Question 02
"""

REFERENCE_IMPLEMENTATION = '''
void cache_init(ReadCache *cache, int size) {
    cache->cache_size = size;
    cache->num_cached = 0;
    cache->hits = 0;
    cache->misses = 0;
    cache->cached_pages = (int *)malloc(size * sizeof(int));
    cache->access_count = (int *)calloc(size, sizeof(int));
    for (int i = 0; i < size; i++) {
        cache->cached_pages[i] = -1;
    }
}

bool cache_lookup(ReadCache *cache, int page_num) {
    for (int i = 0; i < cache->num_cached; i++) {
        if (cache->cached_pages[i] == page_num) {
            cache->access_count[i]++;
            cache->hits++;
            return true;
        }
    }
    cache->misses++;
    return false;
}

void cache_evict_lfu(ReadCache *cache) {
    if (cache->num_cached == 0) return;

    int min_idx = 0;
    int min_freq = cache->access_count[0];
    for (int i = 1; i < cache->num_cached; i++) {
        if (cache->access_count[i] < min_freq) {
            min_freq = cache->access_count[i];
            min_idx = i;
        }
    }

    // Shift elements to remove LFU entry
    for (int i = min_idx; i < cache->num_cached - 1; i++) {
        cache->cached_pages[i] = cache->cached_pages[i + 1];
        cache->access_count[i] = cache->access_count[i + 1];
    }
    cache->num_cached--;
}

void cache_insert(ReadCache *cache, int page_num) {
    // Check if already cached
    for (int i = 0; i < cache->num_cached; i++) {
        if (cache->cached_pages[i] == page_num) {
            cache->access_count[i]++;
            return;
        }
    }

    // Evict if full
    if (cache->num_cached >= cache->cache_size) {
        cache_evict_lfu(cache);
    }

    // Insert new page
    cache->cached_pages[cache->num_cached] = page_num;
    cache->access_count[cache->num_cached] = 1;
    cache->num_cached++;
}

double cache_get_hit_rate(ReadCache *cache) {
    int total = cache->hits + cache->misses;
    if (total == 0) return 0.0;
    return (double)cache->hits / total;
}

void cache_destroy(ReadCache *cache) {
    if (cache->cached_pages) free(cache->cached_pages);
    if (cache->access_count) free(cache->access_count);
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
