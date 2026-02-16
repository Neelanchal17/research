#!/usr/bin/env python3
"""
Reference answer for: Summary Information Not Synced (ext2)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
/* Get a buffer cache entry for a block */
struct buffer_cache_entry *buffer_cache_get(struct buffer_cache *cache, uint64_t block_num) {
    /* First check if block is already in cache */
    for (int i = 0; i < CACHE_SIZE; i++) {
        if (cache->entries[i].valid && cache->entries[i].block_num == block_num) {
            cache->entries[i].ref_count++;
            return &cache->entries[i];
        }
    }

    /* Find a free entry or evict using clock algorithm */
    int start = cache->clock_hand;
    do {
        struct buffer_cache_entry *entry = &cache->entries[cache->clock_hand];

        if (!entry->valid || entry->ref_count == 0) {
            /* Use this entry */
            entry->block_num = block_num;
            entry->valid = true;
            entry->dirty = false;
            entry->ref_count = 1;
            cache->clock_hand = (cache->clock_hand + 1) % CACHE_SIZE;
            return entry;
        }

        cache->clock_hand = (cache->clock_hand + 1) % CACHE_SIZE;
    } while (cache->clock_hand != start);

    return NULL;  /* Cache full */
}

/* Release a buffer cache entry */
void buffer_cache_release(struct buffer_cache *cache, struct buffer_cache_entry *entry) {
    if (entry && entry->ref_count > 0) {
        entry->ref_count--;
    }
}
'''

def get_reference_answer() -> dict:
    """Return the reference answer."""
    return {
        "answer": MCQ_ANSWER,
        "code": REFERENCE_CODE
    }

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=MCQ_ANSWER, code=REFERENCE_CODE)

if __name__ == "__main__":
    ans = get_reference_answer()
    print(f"MCQ Answer: {ans['answer']}")
    print(f"Reference Code:\n{ans['code']}")
