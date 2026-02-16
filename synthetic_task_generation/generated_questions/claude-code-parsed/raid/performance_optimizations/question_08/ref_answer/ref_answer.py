#!/usr/bin/env python3
"""
Reference answer for: RAID Degraded Mode Read Optimization
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void dcache_init(struct degraded_cache *dc, int failed_disk) {
    memset(dc, 0, sizeof(struct degraded_cache));
    dc->failed_disk = failed_disk;
    dc->disk_reads = 0;
    dc->cache_hits = 0;
    dc->total_reads = 0;
}

static int find_in_cache(struct degraded_cache *dc, int stripe) {
    for (int i = 0; i < CACHE_SIZE; i++) {
        if (dc->cache[i].valid && dc->cache[i].stripe == stripe) {
            return i;
        }
    }
    return -1;
}

static int find_cache_slot(struct degraded_cache *dc) {
    /* Find empty or oldest slot */
    int oldest = 0;
    int max_age = -1;

    for (int i = 0; i < CACHE_SIZE; i++) {
        if (!dc->cache[i].valid) {
            return i;
        }
        if (dc->cache[i].age > max_age) {
            max_age = dc->cache[i].age;
            oldest = i;
        }
    }

    return oldest;
}

int dcache_read(struct degraded_cache *dc, uint8_t disks[][100][BLOCK_SIZE],
                int stripe, uint8_t *output) {
    dc->total_reads++;

    /* Age all cache entries */
    for (int i = 0; i < CACHE_SIZE; i++) {
        if (dc->cache[i].valid) {
            dc->cache[i].age++;
        }
    }

    /* Check cache first */
    int cached = find_in_cache(dc, stripe);
    if (cached >= 0) {
        memcpy(output, dc->cache[cached].data, BLOCK_SIZE);
        dc->cache[cached].age = 0;
        dc->cache_hits++;
        return 0;
    }

    /* Cache miss - reconstruct from other disks */
    uint8_t reconstructed[BLOCK_SIZE] = {0};

    for (int d = 0; d < NUM_DISKS; d++) {
        if (d != dc->failed_disk) {
            dc->disk_reads++;
            for (int i = 0; i < BLOCK_SIZE; i++) {
                reconstructed[i] ^= disks[d][stripe][i];
            }
        }
    }

    /* Store in cache */
    int slot = find_cache_slot(dc);
    dc->cache[slot].stripe = stripe;
    memcpy(dc->cache[slot].data, reconstructed, BLOCK_SIZE);
    dc->cache[slot].valid = true;
    dc->cache[slot].age = 0;

    memcpy(output, reconstructed, BLOCK_SIZE);
    return 0;
}

double get_reads_per_block(struct degraded_cache *dc) {
    if (dc->total_reads == 0) return 0.0;
    return (double)dc->disk_reads / dc->total_reads;
}

double get_cache_hit_rate(struct degraded_cache *dc) {
    if (dc->total_reads == 0) return 0.0;
    return (double)dc->cache_hits / dc->total_reads * 100.0;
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
