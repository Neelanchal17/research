#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 3: Imap Cache Performance
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void cache_init(ImapCache *c) {
    c->current_time = 0;
    c->hits = 0;
    c->misses = 0;
    for (int i = 0; i < CACHE_SIZE; i++) {
        c->entries[i].valid = false;
        c->entries[i].access_time = 0;
    }
}

int32_t cache_lookup(ImapCache *c, int32_t inode_num) {
    c->current_time++;
    for (int i = 0; i < CACHE_SIZE; i++) {
        if (c->entries[i].valid && c->entries[i].inode_num == inode_num) {
            c->entries[i].access_time = c->current_time;
            c->hits++;
            return c->entries[i].disk_addr;
        }
    }
    c->misses++;
    return -1;
}

void cache_insert(ImapCache *c, int32_t inode_num, int32_t disk_addr) {
    /* First check if already in cache - update it */
    for (int i = 0; i < CACHE_SIZE; i++) {
        if (c->entries[i].valid && c->entries[i].inode_num == inode_num) {
            c->entries[i].disk_addr = disk_addr;
            c->entries[i].access_time = c->current_time;
            return;
        }
    }

    /* Find empty slot or LRU entry */
    int lru_idx = 0;
    uint32_t min_time = c->entries[0].access_time;

    for (int i = 0; i < CACHE_SIZE; i++) {
        if (!c->entries[i].valid) {
            lru_idx = i;
            break;
        }
        if (c->entries[i].access_time < min_time) {
            min_time = c->entries[i].access_time;
            lru_idx = i;
        }
    }

    c->entries[lru_idx].inode_num = inode_num;
    c->entries[lru_idx].disk_addr = disk_addr;
    c->entries[lru_idx].access_time = c->current_time;
    c->entries[lru_idx].valid = true;
}

double cache_get_hit_rate(ImapCache *c) {
    uint32_t total = c->hits + c->misses;
    if (total == 0) return 0.0;
    return (double)c->hits / total;
}

void cache_invalidate(ImapCache *c, int32_t inode_num) {
    for (int i = 0; i < CACHE_SIZE; i++) {
        if (c->entries[i].valid && c->entries[i].inode_num == inode_num) {
            c->entries[i].valid = false;
            return;
        }
    }
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
