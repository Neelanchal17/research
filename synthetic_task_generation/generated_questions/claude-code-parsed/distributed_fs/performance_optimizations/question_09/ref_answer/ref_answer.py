#!/usr/bin/env python3
"""Reference answer for Implement Lazy Attribute Fetching"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_CODE = '''
/* Note: find_server_file and fetch_attr_group are provided by the test harness */

/* Helper function to find or create a cache entry */
static int find_cache_entry(lazy_attr_manager_t *mgr, const char *path) {
    for (int i = 0; i < MAX_FILES; i++) {
        if (mgr->cache[i].in_use &&
            strcmp(mgr->cache[i].path, path) == 0) {
            return i;
        }
    }
    return -1;
}

/* Helper function to get an empty cache slot */
static int get_empty_cache_slot(lazy_attr_manager_t *mgr) {
    for (int i = 0; i < MAX_FILES; i++) {
        if (!mgr->cache[i].in_use) {
            return i;
        }
    }
    return -1;
}

/* Ensure attribute group is cached, returns cache entry index or -1 */
static int ensure_attr_group(lazy_attr_manager_t *mgr, const char *path, int group) {
    double now = get_current_time();

    /* Check if we have valid cached data for this group */
    int cache_idx = find_cache_entry(mgr, path);
    if (cache_idx >= 0) {
        cached_attrs_t *cached = &mgr->cache[cache_idx];
        if (now < cached->expires_at && cached->fetched_groups[group]) {
            return cache_idx;
        }
        /* Cache expired, need to refetch */
        if (now >= cached->expires_at) {
            /* Reset the cache entry */
            for (int i = 0; i < NUM_ATTR_GROUPS; i++) {
                cached->fetched_groups[i] = false;
            }
        }
    }

    /* Need to fetch from server */
    full_attributes_t *attrs = fetch_attr_group(mgr, path, group);
    if (attrs == NULL) {
        return -1;
    }

    /* Update or create cache entry */
    if (cache_idx < 0) {
        cache_idx = get_empty_cache_slot(mgr);
        if (cache_idx < 0) {
            return -1;  /* No cache slot available */
        }
        mgr->cache[cache_idx].in_use = true;
        strncpy(mgr->cache[cache_idx].path, path, MAX_PATH_LEN - 1);
        mgr->cache[cache_idx].path[MAX_PATH_LEN - 1] = '\\0';
        for (int i = 0; i < NUM_ATTR_GROUPS; i++) {
            mgr->cache[cache_idx].fetched_groups[i] = false;
        }
    }

    cached_attrs_t *cached = &mgr->cache[cache_idx];
    cached->attrs = *attrs;
    cached->fetched_groups[group] = true;
    cached->expires_at = now + mgr->cache_timeout_sec;

    return cache_idx;
}

void lazy_attr_manager_init(lazy_attr_manager_t *mgr, double server_latency_ms,
                            double cache_timeout_sec) {
    mgr->server_latency_ms = server_latency_ms;
    mgr->cache_timeout_sec = cache_timeout_sec;
    mgr->attr_fetch_count = 0;
    mgr->file_count = 0;

    for (int i = 0; i < MAX_FILES; i++) {
        mgr->server_files[i].in_use = false;
        mgr->cache[i].in_use = false;
    }
}

int create_file(lazy_attr_manager_t *mgr, const char *path) {
    /* Find an empty slot */
    int slot = -1;
    for (int i = 0; i < MAX_FILES; i++) {
        if (!mgr->server_files[i].in_use) {
            slot = i;
            break;
        }
    }

    if (slot < 0) {
        return -1;  /* No available slot */
    }

    server_file_t *file = &mgr->server_files[slot];
    strncpy(file->path, path, MAX_PATH_LEN - 1);
    file->path[MAX_PATH_LEN - 1] = '\\0';

    double now = get_current_time();
    file->attrs.size = 0;
    file->attrs.mode = 0644;
    file->attrs.uid = 1000;
    file->attrs.gid = 1000;
    file->attrs.atime = now;
    file->attrs.mtime = now;
    file->attrs.ctime = now;
    file->attrs.nlink = 1;
    file->attrs.blocks = 0;
    file->in_use = true;
    mgr->file_count++;

    /* Clear any cached data for this path */
    int cache_idx = find_cache_entry(mgr, path);
    if (cache_idx >= 0) {
        mgr->cache[cache_idx].in_use = false;
    }

    return 0;
}

int get_size(lazy_attr_manager_t *mgr, const char *path, int64_t *out_size) {
    int cache_idx = ensure_attr_group(mgr, path, ATTR_GROUP_SIZE);
    if (cache_idx < 0) {
        return -1;
    }
    *out_size = mgr->cache[cache_idx].attrs.size;
    return 0;
}

int get_mode(lazy_attr_manager_t *mgr, const char *path, int *out_mode) {
    int cache_idx = ensure_attr_group(mgr, path, ATTR_GROUP_MODE);
    if (cache_idx < 0) {
        return -1;
    }
    *out_mode = mgr->cache[cache_idx].attrs.mode;
    return 0;
}

int get_mtime(lazy_attr_manager_t *mgr, const char *path, double *out_mtime) {
    int cache_idx = ensure_attr_group(mgr, path, ATTR_GROUP_TIMESTAMPS);
    if (cache_idx < 0) {
        return -1;
    }
    *out_mtime = mgr->cache[cache_idx].attrs.mtime;
    return 0;
}

int get_atime(lazy_attr_manager_t *mgr, const char *path, double *out_atime) {
    int cache_idx = ensure_attr_group(mgr, path, ATTR_GROUP_TIMESTAMPS);
    if (cache_idx < 0) {
        return -1;
    }
    *out_atime = mgr->cache[cache_idx].attrs.atime;
    return 0;
}

void invalidate(lazy_attr_manager_t *mgr, const char *path) {
    int cache_idx = find_cache_entry(mgr, path);
    if (cache_idx >= 0) {
        mgr->cache[cache_idx].in_use = false;
    }
}

int get_attr_fetch_count(lazy_attr_manager_t *mgr) {
    return mgr->attr_fetch_count;
}
'''

def get_reference_answer():
    return REFERENCE_CODE


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_CODE)

if __name__ == "__main__":
    print(get_reference_answer())
