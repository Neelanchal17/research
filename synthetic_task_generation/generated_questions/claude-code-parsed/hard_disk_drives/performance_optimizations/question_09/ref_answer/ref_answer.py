#!/usr/bin/env python3
"""
Reference answer for: Disk Cache Management
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
static int find_block(struct disk_cache *cache, int lba) {
    for (int i = 0; i < cache->max_blocks; i++) {
        if (cache->blocks[i].valid && cache->blocks[i].lba == lba) {
            return i;
        }
    }
    return -1;
}

static int find_evict_candidate(struct disk_cache *cache) {
    /* First try to find a clean block with oldest access */
    int oldest_clean = -1;
    int oldest_clean_time = 0x7FFFFFFF;

    for (int i = 0; i < cache->max_blocks; i++) {
        if (cache->blocks[i].valid && !cache->blocks[i].dirty) {
            if (cache->blocks[i].last_access < oldest_clean_time) {
                oldest_clean_time = cache->blocks[i].last_access;
                oldest_clean = i;
            }
        }
    }

    if (oldest_clean >= 0) return oldest_clean;

    /* All blocks dirty, find oldest */
    int oldest = -1;
    int oldest_time = 0x7FFFFFFF;

    for (int i = 0; i < cache->max_blocks; i++) {
        if (cache->blocks[i].valid) {
            if (cache->blocks[i].last_access < oldest_time) {
                oldest_time = cache->blocks[i].last_access;
                oldest = i;
            }
        }
    }

    return oldest;
}

static int find_free_slot(struct disk_cache *cache) {
    for (int i = 0; i < cache->max_blocks; i++) {
        if (!cache->blocks[i].valid) {
            return i;
        }
    }
    return -1;
}

void cache_init(struct disk_cache *cache, int max_blocks, int block_size) {
    memset(cache, 0, sizeof(struct disk_cache));
    cache->max_blocks = max_blocks < MAX_CACHE_BLOCKS ? max_blocks : MAX_CACHE_BLOCKS;
    cache->block_size = block_size;
    cache->access_counter = 0;
    cache->read_hits = 0;
    cache->read_misses = 0;
    cache->write_hits = 0;
    cache->write_misses = 0;

    for (int i = 0; i < MAX_CACHE_BLOCKS; i++) {
        cache->blocks[i].valid = false;
    }
}

bool cache_read(struct disk_cache *cache, int lba, char *out_data) {
    int idx = find_block(cache, lba);

    if (idx >= 0) {
        /* Hit */
        cache->read_hits++;
        cache->blocks[idx].last_access = ++cache->access_counter;
        if (out_data) {
            memcpy(out_data, cache->blocks[idx].data, cache->block_size);
        }
        return true;
    }

    /* Miss */
    cache->read_misses++;

    /* Find slot */
    idx = find_free_slot(cache);
    if (idx < 0) {
        idx = find_evict_candidate(cache);
    }

    if (idx >= 0) {
        cache->blocks[idx].lba = lba;
        cache->blocks[idx].valid = true;
        cache->blocks[idx].dirty = false;
        cache->blocks[idx].last_access = ++cache->access_counter;
        memset(cache->blocks[idx].data, 0, cache->block_size);
        if (out_data) {
            memcpy(out_data, cache->blocks[idx].data, cache->block_size);
        }
    }

    return false;
}

bool cache_write(struct disk_cache *cache, int lba, const char *data) {
    int idx = find_block(cache, lba);
    bool hit = (idx >= 0);

    if (hit) {
        cache->write_hits++;
    } else {
        cache->write_misses++;
        idx = find_free_slot(cache);
        if (idx < 0) {
            idx = find_evict_candidate(cache);
        }
    }

    if (idx >= 0) {
        cache->blocks[idx].lba = lba;
        cache->blocks[idx].valid = true;
        cache->blocks[idx].dirty = true;
        cache->blocks[idx].last_access = ++cache->access_counter;
        if (data) {
            memcpy(cache->blocks[idx].data, data, cache->block_size);
        }
    }

    return hit;
}

int cache_flush(struct disk_cache *cache, int *out_lbas, int max_lbas) {
    /* Collect dirty LBAs */
    int dirty_lbas[MAX_CACHE_BLOCKS];
    int dirty_count = 0;

    for (int i = 0; i < cache->max_blocks; i++) {
        if (cache->blocks[i].valid && cache->blocks[i].dirty) {
            dirty_lbas[dirty_count++] = cache->blocks[i].lba;
        }
    }

    /* Sort dirty LBAs (SCAN order) */
    for (int i = 0; i < dirty_count - 1; i++) {
        for (int j = i + 1; j < dirty_count; j++) {
            if (dirty_lbas[i] > dirty_lbas[j]) {
                int tmp = dirty_lbas[i];
                dirty_lbas[i] = dirty_lbas[j];
                dirty_lbas[j] = tmp;
            }
        }
    }

    /* Copy to output and mark clean */
    int result_count = 0;
    for (int i = 0; i < dirty_count && i < max_lbas; i++) {
        out_lbas[result_count++] = dirty_lbas[i];
    }

    /* Mark all as clean */
    for (int i = 0; i < cache->max_blocks; i++) {
        if (cache->blocks[i].valid && cache->blocks[i].dirty) {
            cache->blocks[i].dirty = false;
        }
    }

    return result_count;
}

int cache_get_read_hits(struct disk_cache *cache) {
    return cache->read_hits;
}

int cache_get_dirty_count(struct disk_cache *cache) {
    int count = 0;
    for (int i = 0; i < cache->max_blocks; i++) {
        if (cache->blocks[i].valid && cache->blocks[i].dirty) {
            count++;
        }
    }
    return count;
}

double cache_get_hit_rate(struct disk_cache *cache) {
    int total = cache->read_hits + cache->read_misses;
    if (total == 0) return 0.0;
    return (double)cache->read_hits / total;
}
'''

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
