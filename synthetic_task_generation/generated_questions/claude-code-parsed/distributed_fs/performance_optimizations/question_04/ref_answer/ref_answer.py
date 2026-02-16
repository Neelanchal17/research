#!/usr/bin/env python3
"""Reference answer for Optimize Path Traversal with Directory Entry Caching"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_CODE = '''
/* Note: find_server_entry, get_or_create_server_entry, and server_lookup
   are provided by the test harness */

/* Helper: Find cache entry by path */
static dentry_cache_entry_t* find_cache_entry(nfs_path_manager_t *mgr, const char *path) {
    for (int i = 0; i < MAX_CACHE_ENTRIES; i++) {
        if (mgr->dentry_cache[i].in_use && strcmp(mgr->dentry_cache[i].path, path) == 0) {
            return &mgr->dentry_cache[i];
        }
    }
    return NULL;
}

/* Helper: Get or create cache entry */
static dentry_cache_entry_t* get_or_create_cache_entry(nfs_path_manager_t *mgr, const char *path) {
    dentry_cache_entry_t *entry = find_cache_entry(mgr, path);
    if (entry) return entry;

    /* Find empty slot */
    for (int i = 0; i < MAX_CACHE_ENTRIES; i++) {
        if (!mgr->dentry_cache[i].in_use) {
            entry = &mgr->dentry_cache[i];
            strncpy(entry->path, path, MAX_PATH_LEN - 1);
            entry->path[MAX_PATH_LEN - 1] = '\\0';
            entry->in_use = true;
            return entry;
        }
    }
    return NULL;
}

/* LOOKUP with caching */
static int lookup_with_cache(nfs_path_manager_t *mgr, const char *parent_path,
                              const char *name, bool *is_dir_out, int *fh_out) {
    char full_path[MAX_PATH_LEN];
    int parent_len = strlen(parent_path);

    /* Build full path */
    if (parent_len > 0 && parent_path[parent_len - 1] == '/') {
        snprintf(full_path, MAX_PATH_LEN, "%s%s", parent_path, name);
    } else {
        snprintf(full_path, MAX_PATH_LEN, "%s/%s", parent_path, name);
    }

    double now = get_current_time();

    /* Check cache */
    dentry_cache_entry_t *cache_entry = find_cache_entry(mgr, full_path);
    if (cache_entry && now < cache_entry->expires_at) {
        if (cache_entry->is_negative) {
            return -1;  /* Cached negative result */
        }
        if (is_dir_out) *is_dir_out = cache_entry->is_dir;
        if (fh_out) *fh_out = cache_entry->file_handle;
        return 0;
    }

    /* Remove expired entry */
    if (cache_entry) {
        cache_entry->in_use = false;
    }

    /* Cache miss - do actual lookup */
    bool is_dir = false;
    int fh = -1;
    int result = server_lookup(mgr, full_path, &is_dir, &fh);

    cache_entry = get_or_create_cache_entry(mgr, full_path);
    if (cache_entry) {
        if (result < 0) {
            /* Negative cache */
            cache_entry->file_handle = -1;
            cache_entry->is_dir = false;
            cache_entry->expires_at = now + mgr->negative_cache_timeout_sec;
            cache_entry->is_negative = true;
        } else {
            /* Positive cache */
            cache_entry->file_handle = fh;
            cache_entry->is_dir = is_dir;
            cache_entry->expires_at = now + mgr->cache_timeout_sec;
            cache_entry->is_negative = false;
        }
    }

    if (result == 0) {
        if (is_dir_out) *is_dir_out = is_dir;
        if (fh_out) *fh_out = fh;
    }
    return result;
}

void path_manager_init(nfs_path_manager_t *mgr, double server_latency_ms,
                       double cache_timeout_sec, double negative_cache_timeout_sec) {
    mgr->server_latency_ms = server_latency_ms;
    mgr->cache_timeout_sec = cache_timeout_sec;
    mgr->negative_cache_timeout_sec = negative_cache_timeout_sec;
    mgr->lookup_count = 0;
    mgr->next_fh = 1;

    /* Initialize server fs with root entry */
    for (int i = 0; i < MAX_PATHS; i++) {
        mgr->server_fs[i].in_use = false;
    }
    mgr->server_fs[0].in_use = true;
    strcpy(mgr->server_fs[0].path, "/");
    mgr->server_fs[0].is_dir = true;
    mgr->server_fs[0].file_handle = 0;

    /* Initialize cache */
    for (int i = 0; i < MAX_CACHE_ENTRIES; i++) {
        mgr->dentry_cache[i].in_use = false;
    }
}

void create_path(nfs_path_manager_t *mgr, const char *path, bool is_dir) {
    char current[MAX_PATH_LEN] = "";
    char part[MAX_PATH_LEN];
    const char *p = path;

    /* Skip leading slash */
    if (*p == '/') p++;

    while (*p) {
        /* Extract next path component */
        int i = 0;
        while (*p && *p != '/' && i < MAX_PATH_LEN - 1) {
            part[i++] = *p++;
        }
        part[i] = '\\0';

        if (i == 0) {
            if (*p == '/') p++;
            continue;
        }

        /* Build current path */
        char new_path[MAX_PATH_LEN];
        snprintf(new_path, MAX_PATH_LEN, "%s/%s", current, part);
        strcpy(current, new_path);

        /* Check if this is the last component */
        bool is_last = (*p == '\\0' || (p[0] == '/' && p[1] == '\\0'));
        bool entry_is_dir = is_last ? is_dir : true;

        /* Create entry if not exists */
        server_entry_t *entry = find_server_entry(mgr, current);
        if (!entry) {
            get_or_create_server_entry(mgr, current, entry_is_dir);

            /* Invalidate negative cache for this path */
            dentry_cache_entry_t *cache_entry = find_cache_entry(mgr, current);
            if (cache_entry && cache_entry->is_negative) {
                cache_entry->in_use = false;
            }
        }

        if (*p == '/') p++;
    }
}

int resolve_path(nfs_path_manager_t *mgr, const char *path, int *fh_out) {
    if (strcmp(path, "/") == 0) {
        if (fh_out) *fh_out = 0;
        return 0;
    }

    char current_path[MAX_PATH_LEN] = "";
    char part[MAX_PATH_LEN];
    const char *p = path;

    /* Skip leading slash */
    if (*p == '/') p++;

    int last_fh = -1;
    bool last_is_dir = false;

    while (*p) {
        /* Extract next path component */
        int i = 0;
        while (*p && *p != '/' && i < MAX_PATH_LEN - 1) {
            part[i++] = *p++;
        }
        part[i] = '\\0';

        if (i == 0) {
            if (*p == '/') p++;
            continue;
        }

        const char *parent = (strlen(current_path) == 0) ? "/" : current_path;
        if (lookup_with_cache(mgr, parent, part, &last_is_dir, &last_fh) < 0) {
            return -1;
        }

        /* Update current path */
        char new_path[MAX_PATH_LEN];
        snprintf(new_path, MAX_PATH_LEN, "%s/%s", current_path, part);
        strcpy(current_path, new_path);

        if (*p == '/') p++;
    }

    if (fh_out) *fh_out = last_fh;
    return 0;
}

void invalidate_directory(nfs_path_manager_t *mgr, const char *dir_path) {
    char normalized[MAX_PATH_LEN];
    strncpy(normalized, dir_path, MAX_PATH_LEN - 1);
    normalized[MAX_PATH_LEN - 1] = '\\0';

    /* Remove trailing slash */
    int len = strlen(normalized);
    if (len > 1 && normalized[len - 1] == '/') {
        normalized[len - 1] = '\\0';
    }

    char prefix[MAX_PATH_LEN];
    snprintf(prefix, MAX_PATH_LEN, "%s/", normalized);

    for (int i = 0; i < MAX_CACHE_ENTRIES; i++) {
        if (mgr->dentry_cache[i].in_use) {
            if (strncmp(mgr->dentry_cache[i].path, prefix, strlen(prefix)) == 0 ||
                strcmp(mgr->dentry_cache[i].path, normalized) == 0) {
                mgr->dentry_cache[i].in_use = false;
            }
        }
    }
}

int get_lookup_count(nfs_path_manager_t *mgr) {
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
