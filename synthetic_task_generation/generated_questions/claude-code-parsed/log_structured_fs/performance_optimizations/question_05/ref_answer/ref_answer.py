#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 5: Read Ahead for Sequential Access
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void ra_init(ReadAhead *ra) {
    for (int i = 0; i < CACHE_SIZE; i++) {
        ra->cache[i].valid = false;
    }
    ra->last_inode = -1;
    ra->last_block = -1;
    ra->sequential_count = 0;
    ra->prefetch_hits = 0;
    ra->total_reads = 0;
}

bool ra_is_cached(ReadAhead *ra, int32_t inode, int32_t block_num) {
    for (int i = 0; i < CACHE_SIZE; i++) {
        if (ra->cache[i].valid &&
            ra->cache[i].inode == inode &&
            ra->cache[i].block_num == block_num) {
            return true;
        }
    }
    return false;
}

bool ra_read(ReadAhead *ra, int32_t inode, int32_t block_num) {
    ra->total_reads++;

    /* Track sequential pattern */
    if (ra->last_inode == inode && ra->last_block == block_num - 1) {
        ra->sequential_count++;
    } else {
        ra->sequential_count = 0;
    }
    ra->last_inode = inode;
    ra->last_block = block_num;

    /* Check cache */
    if (ra_is_cached(ra, inode, block_num)) {
        ra->prefetch_hits++;
        return true;
    }
    return false;
}

void ra_add_to_cache(ReadAhead *ra, int32_t inode, int32_t block_num) {
    /* Find empty or oldest slot */
    for (int i = 0; i < CACHE_SIZE; i++) {
        if (!ra->cache[i].valid) {
            ra->cache[i].inode = inode;
            ra->cache[i].block_num = block_num;
            ra->cache[i].valid = true;
            return;
        }
    }
    /* Evict first slot if full */
    ra->cache[0].inode = inode;
    ra->cache[0].block_num = block_num;
}

void ra_prefetch(ReadAhead *ra, int32_t inode, int32_t start_block) {
    /* Prefetch next PREFETCH_SIZE blocks */
    for (int i = 0; i < PREFETCH_SIZE; i++) {
        if (!ra_is_cached(ra, inode, start_block + i)) {
            ra_add_to_cache(ra, inode, start_block + i);
        }
    }
}

double ra_get_hit_rate(ReadAhead *ra) {
    if (ra->total_reads == 0) return 0.0;
    return (double)ra->prefetch_hits / ra->total_reads;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
