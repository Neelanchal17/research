#!/usr/bin/env python3
"""Reference answer for Add Negative Lookup Caching"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_CODE = '''
/* Note: server_lookup is provided by the test harness */

/* Internal helper: Find cache entry for path */
static cache_entry_t* find_cache_entry(lookup_manager_t *mgr, const char *path) {
    for (int i = 0; i < MAX_CACHE_ENTRIES; i++) {
        if (mgr->cache[i].in_use &&
            strcmp(mgr->cache[i].path, path) == 0) {
            return &mgr->cache[i];
        }
    }
    return NULL;
}

/* Internal helper: Find empty cache slot */
static cache_entry_t* find_empty_cache_slot(lookup_manager_t *mgr) {
    for (int i = 0; i < MAX_CACHE_ENTRIES; i++) {
        if (!mgr->cache[i].in_use) {
            return &mgr->cache[i];
        }
    }
    return NULL;
}

void lookup_manager_init(lookup_manager_t *mgr, double server_latency_ms,
                         double positive_cache_timeout, double negative_cache_timeout) {
    mgr->server_latency_ms = server_latency_ms;
    mgr->positive_cache_timeout = positive_cache_timeout;
    mgr->negative_cache_timeout = negative_cache_timeout;
    mgr->lookup_count = 0;
    mgr->next_fh = 1;

    for (int i = 0; i < MAX_FILES; i++) {
        mgr->server_files[i].in_use = false;
    }
    for (int i = 0; i < MAX_CACHE_ENTRIES; i++) {
        mgr->cache[i].in_use = false;
    }
}

int create_file(lookup_manager_t *mgr, const char *path) {
    /* Find empty server file slot */
    int slot = -1;
    for (int i = 0; i < MAX_FILES; i++) {
        if (!mgr->server_files[i].in_use) {
            slot = i;
            break;
        }
    }
    if (slot < 0) {
        return -1;  /* No space */
    }

    int fh = mgr->next_fh++;
    strncpy(mgr->server_files[slot].path, path, MAX_PATH_LEN - 1);
    mgr->server_files[slot].path[MAX_PATH_LEN - 1] = '\\0';
    mgr->server_files[slot].file_handle = fh;
    mgr->server_files[slot].in_use = true;

    /* Invalidate any negative cache entry for this path */
    cache_entry_t *entry = find_cache_entry(mgr, path);
    if (entry && entry->is_negative) {
        entry->in_use = false;
    }

    /* Add positive cache entry */
    cache_entry_t *cache_slot = find_cache_entry(mgr, path);
    if (!cache_slot) {
        cache_slot = find_empty_cache_slot(mgr);
    }
    if (cache_slot) {
        strncpy(cache_slot->path, path, MAX_PATH_LEN - 1);
        cache_slot->path[MAX_PATH_LEN - 1] = '\\0';
        cache_slot->file_handle = fh;
        cache_slot->expires_at = get_current_time() + mgr->positive_cache_timeout;
        cache_slot->is_negative = false;
        cache_slot->in_use = true;
    }

    return fh;
}

void delete_file(lookup_manager_t *mgr, const char *path) {
    /* Remove from server files */
    for (int i = 0; i < MAX_FILES; i++) {
        if (mgr->server_files[i].in_use &&
            strcmp(mgr->server_files[i].path, path) == 0) {
            mgr->server_files[i].in_use = false;
            break;
        }
    }

    /* Invalidate cache entry */
    cache_entry_t *entry = find_cache_entry(mgr, path);
    if (entry) {
        entry->in_use = false;
    }
}

int lookup(lookup_manager_t *mgr, const char *path) {
    double now = get_current_time();

    /* Check cache first */
    cache_entry_t *entry = find_cache_entry(mgr, path);
    if (entry) {
        if (now < entry->expires_at) {
            /* Cache hit - return cached result */
            return entry->file_handle;  /* -1 for negative cache */
        }
        /* Expired - remove entry */
        entry->in_use = false;
    }

    /* Cache miss - contact server */
    int result = server_lookup(mgr, path);

    /* Cache the result */
    cache_entry_t *cache_slot = find_empty_cache_slot(mgr);
    if (cache_slot) {
        strncpy(cache_slot->path, path, MAX_PATH_LEN - 1);
        cache_slot->path[MAX_PATH_LEN - 1] = '\\0';
        cache_slot->file_handle = result;
        cache_slot->is_negative = (result < 0);
        if (cache_slot->is_negative) {
            cache_slot->expires_at = now + mgr->negative_cache_timeout;
        } else {
            cache_slot->expires_at = now + mgr->positive_cache_timeout;
        }
        cache_slot->in_use = true;
    }

    return result;
}

int exists(lookup_manager_t *mgr, const char *path) {
    return lookup(mgr, path) >= 0 ? 1 : 0;
}

void invalidate(lookup_manager_t *mgr, const char *path) {
    cache_entry_t *entry = find_cache_entry(mgr, path);
    if (entry) {
        entry->in_use = false;
    }
}

int get_lookup_count(lookup_manager_t *mgr) {
    return mgr->lookup_count;
}
'''

def get_reference_answer():
    return REFERENCE_CODE


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_CODE)

if __name__ == "__main__":
    print(get_reference_answer())
