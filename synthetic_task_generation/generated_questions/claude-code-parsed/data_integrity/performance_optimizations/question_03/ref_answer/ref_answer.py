#!/usr/bin/env python3
"""
Reference answer for: Performance Optimizations Question 3: Checksum Caching

Answer Derivation:
    This implementation provides a checksum cache with:
    1. TTL-based expiration
    2. LRU eviction when cache is full
    3. Range invalidation for efficient bulk operations
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference C code implementation."""
    return """
/* Initialize the cache */
void cache_init(ChecksumCache *cache, int max_entries, int ttl_seconds) {
    if (cache == NULL) return;

    cache->max_entries = max_entries;
    if (cache->max_entries > MAX_CACHE_ENTRIES) {
        cache->max_entries = MAX_CACHE_ENTRIES;
    }
    cache->ttl_seconds = ttl_seconds;
    cache->current_count = 0;
    cache->stats.hits = 0;
    cache->stats.misses = 0;
    cache->stats.evictions = 0;

    for (int i = 0; i < MAX_CACHE_ENTRIES; i++) {
        cache->entries[i].valid = false;
    }
}

/* Find index of entry with given sector, or -1 if not found */
static int find_entry(ChecksumCache *cache, uint64_t sector) {
    for (int i = 0; i < cache->max_entries; i++) {
        if (cache->entries[i].valid && cache->entries[i].sector == sector) {
            return i;
        }
    }
    return -1;
}

/* Find the LRU entry index */
static int find_lru_entry(ChecksumCache *cache) {
    int lru_idx = -1;
    int oldest_time = 0x7FFFFFFF;

    for (int i = 0; i < cache->max_entries; i++) {
        if (cache->entries[i].valid) {
            if (cache->entries[i].access_time < oldest_time) {
                oldest_time = cache->entries[i].access_time;
                lru_idx = i;
            }
        }
    }
    return lru_idx;
}

/* Find a free slot or evict LRU */
static int get_free_slot(ChecksumCache *cache) {
    /* First, look for an empty slot */
    for (int i = 0; i < cache->max_entries; i++) {
        if (!cache->entries[i].valid) {
            return i;
        }
    }

    /* Cache is full, evict LRU */
    int lru_idx = find_lru_entry(cache);
    if (lru_idx >= 0) {
        cache->entries[lru_idx].valid = false;
        cache->current_count--;
        cache->stats.evictions++;
    }
    return lru_idx;
}

/* Insert or update a checksum entry */
void cache_insert(ChecksumCache *cache, uint64_t sector, uint32_t checksum, int current_time) {
    if (cache == NULL) return;

    /* Check if entry already exists */
    int idx = find_entry(cache, sector);
    if (idx >= 0) {
        /* Update existing entry */
        cache->entries[idx].checksum = checksum;
        cache->entries[idx].insert_time = current_time;
        cache->entries[idx].access_time = current_time;
        return;
    }

    /* Need a new slot */
    idx = get_free_slot(cache);
    if (idx < 0) return;

    cache->entries[idx].sector = sector;
    cache->entries[idx].checksum = checksum;
    cache->entries[idx].insert_time = current_time;
    cache->entries[idx].access_time = current_time;
    cache->entries[idx].valid = true;
    cache->current_count++;
}

/* Look up a checksum */
CacheResult cache_lookup(ChecksumCache *cache, uint64_t sector, int current_time) {
    CacheResult result = {false, 0};

    if (cache == NULL) return result;

    int idx = find_entry(cache, sector);
    if (idx < 0) {
        cache->stats.misses++;
        return result;
    }

    /* Check TTL */
    if (current_time - cache->entries[idx].insert_time > cache->ttl_seconds) {
        /* Entry expired */
        cache->entries[idx].valid = false;
        cache->current_count--;
        cache->stats.misses++;
        return result;
    }

    /* Cache hit */
    cache->entries[idx].access_time = current_time;
    cache->stats.hits++;
    result.hit = true;
    result.checksum = cache->entries[idx].checksum;
    return result;
}

/* Invalidate a single entry */
void cache_invalidate(ChecksumCache *cache, uint64_t sector) {
    if (cache == NULL) return;

    int idx = find_entry(cache, sector);
    if (idx >= 0) {
        cache->entries[idx].valid = false;
        cache->current_count--;
    }
}

/* Invalidate a range of entries */
void cache_invalidate_range(ChecksumCache *cache, uint64_t start_sector, uint64_t end_sector) {
    if (cache == NULL) return;
    if (start_sector > end_sector) return;

    for (int i = 0; i < cache->max_entries; i++) {
        if (cache->entries[i].valid) {
            if (cache->entries[i].sector >= start_sector &&
                cache->entries[i].sector <= end_sector) {
                cache->entries[i].valid = false;
                cache->current_count--;
            }
        }
    }
}

/* Get cache statistics */
CacheStats cache_get_stats(ChecksumCache *cache) {
    CacheStats empty = {0, 0, 0};
    if (cache == NULL) return empty;
    return cache->stats;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
