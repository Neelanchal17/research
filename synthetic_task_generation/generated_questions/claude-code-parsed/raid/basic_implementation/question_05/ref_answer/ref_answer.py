#!/usr/bin/env python3
"""
Reference answer for: RAID Write-Back Cache
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void cache_init(CachedRAID *array, int max_entries) {
    memset(array, 0, sizeof(CachedRAID));
    array->max_cache_size = max_entries;
    if (array->max_cache_size > MAX_CACHE_ENTRIES) {
        array->max_cache_size = MAX_CACHE_ENTRIES;
    }
    array->cache_count = 0;
    array->total_writes = 0;
    array->cache_hits = 0;
    array->flushes = 0;
}

static int find_cache_entry(CachedRAID *array, int stripe, int disk) {
    for (int i = 0; i < array->cache_count; i++) {
        if (array->cache[i].stripe == stripe &&
            array->cache[i].disk == disk) {
            return i;
        }
    }
    return -1;
}

static void evict_oldest(CachedRAID *array) {
    if (array->cache_count == 0) return;

    /* Find oldest entry */
    int oldest = 0;
    for (int i = 1; i < array->cache_count; i++) {
        if (array->cache[i].age > array->cache[oldest].age) {
            oldest = i;
        }
    }

    /* Write to disk if dirty */
    if (array->cache[oldest].dirty) {
        int s = array->cache[oldest].stripe;
        int d = array->cache[oldest].disk;
        memcpy(array->disks[d][s], array->cache[oldest].data, BLOCK_SIZE);
        array->flushes++;
    }

    /* Remove entry */
    for (int i = oldest; i < array->cache_count - 1; i++) {
        array->cache[i] = array->cache[i + 1];
    }
    array->cache_count--;
}

int cache_write(CachedRAID *array, int stripe, int disk, uint8_t *data) {
    array->total_writes++;

    /* Age all entries */
    for (int i = 0; i < array->cache_count; i++) {
        array->cache[i].age++;
    }

    /* Check if already in cache */
    int idx = find_cache_entry(array, stripe, disk);
    if (idx >= 0) {
        memcpy(array->cache[idx].data, data, BLOCK_SIZE);
        array->cache[idx].dirty = true;
        array->cache[idx].age = 0;
        array->cache_hits++;
        return 0;
    }

    /* Evict if full */
    while (array->cache_count >= array->max_cache_size) {
        evict_oldest(array);
    }

    /* Add new entry */
    idx = array->cache_count++;
    array->cache[idx].stripe = stripe;
    array->cache[idx].disk = disk;
    memcpy(array->cache[idx].data, data, BLOCK_SIZE);
    array->cache[idx].dirty = true;
    array->cache[idx].age = 0;

    return 0;
}

int cache_read(CachedRAID *array, int stripe, int disk, uint8_t *output) {
    /* Check cache first */
    int idx = find_cache_entry(array, stripe, disk);
    if (idx >= 0) {
        memcpy(output, array->cache[idx].data, BLOCK_SIZE);
        array->cache[idx].age = 0;
        array->cache_hits++;
        return 0;
    }

    /* Read from disk */
    memcpy(output, array->disks[disk][stripe], BLOCK_SIZE);
    return 0;
}

int cache_flush(CachedRAID *array) {
    for (int i = 0; i < array->cache_count; i++) {
        if (array->cache[i].dirty) {
            int s = array->cache[i].stripe;
            int d = array->cache[i].disk;
            memcpy(array->disks[d][s], array->cache[i].data, BLOCK_SIZE);
            array->cache[i].dirty = false;
            array->flushes++;
        }
    }
    return 0;
}

int cache_hit_ratio(CachedRAID *array) {
    if (array->total_writes == 0) return 0;
    return (array->cache_hits * 100) / array->total_writes;
}

int cache_dirty_count(CachedRAID *array) {
    int count = 0;
    for (int i = 0; i < array->cache_count; i++) {
        if (array->cache[i].dirty) count++;
    }
    return count;
}
'''

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
