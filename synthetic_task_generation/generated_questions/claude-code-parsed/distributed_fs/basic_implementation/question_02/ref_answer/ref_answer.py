#!/usr/bin/env python3
"""Reference answer for NFS Attribute Cache Implementation"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
static bool fh_equals(nfs_fh_t *a, nfs_fh_t *b) {
    return a->volume_id == b->volume_id && 
           a->inode_num == b->inode_num && 
           a->generation == b->generation;
}

void attr_cache_init(attr_cache_t *cache, int timeout_sec) {
    cache->timeout_sec = timeout_sec;
    cache->entry_count = 0;
    for (int i = 0; i < MAX_CACHE_ENTRIES; i++) {
        cache->entries[i].valid = false;
    }
}

int attr_cache_store(attr_cache_t *cache, nfs_fh_t *fh, file_attrs_t *attrs, time_t current_time) {
    /* First check if entry already exists */
    for (int i = 0; i < MAX_CACHE_ENTRIES; i++) {
        if (cache->entries[i].valid && fh_equals(&cache->entries[i].fh, fh)) {
            cache->entries[i].attrs = *attrs;
            cache->entries[i].cache_time = current_time;
            return 0;
        }
    }
    /* Find an invalid slot */
    for (int i = 0; i < MAX_CACHE_ENTRIES; i++) {
        if (!cache->entries[i].valid) {
            cache->entries[i].fh = *fh;
            cache->entries[i].attrs = *attrs;
            cache->entries[i].cache_time = current_time;
            cache->entries[i].valid = true;
            cache->entry_count++;
            return 0;
        }
    }
    return -1; /* Cache full */
}

int attr_cache_lookup(attr_cache_t *cache, nfs_fh_t *fh, file_attrs_t *attrs_out, time_t current_time) {
    for (int i = 0; i < MAX_CACHE_ENTRIES; i++) {
        if (cache->entries[i].valid && fh_equals(&cache->entries[i].fh, fh)) {
            /* Check if expired */
            if (cache->entries[i].cache_time + cache->timeout_sec <= current_time) {
                return -1; /* Expired */
            }
            *attrs_out = cache->entries[i].attrs;
            return 0;
        }
    }
    return -1; /* Not found */
}

int attr_cache_invalidate(attr_cache_t *cache, nfs_fh_t *fh) {
    for (int i = 0; i < MAX_CACHE_ENTRIES; i++) {
        if (cache->entries[i].valid && fh_equals(&cache->entries[i].fh, fh)) {
            cache->entries[i].valid = false;
            cache->entry_count--;
            return 0;
        }
    }
    return -1;
}

bool attr_cache_file_changed(attr_cache_t *cache, nfs_fh_t *fh, time_t server_mtime, time_t current_time) {
    file_attrs_t attrs;
    if (attr_cache_lookup(cache, fh, &attrs, current_time) != 0) {
        return true; /* Not found or expired - assume changed */
    }
    return attrs.mtime != server_mtime;
}
'''

def get_reference_answer():
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
