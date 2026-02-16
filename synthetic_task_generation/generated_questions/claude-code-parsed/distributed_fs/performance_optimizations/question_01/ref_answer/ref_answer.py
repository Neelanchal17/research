#!/usr/bin/env python3
"""Reference answer for Optimize NFS Attribute Cache Lookup"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_CODE = '''
/* Note: server_getattr and server_setattr are provided by the test harness */

void nfs_manager_init(nfs_attr_manager_t *mgr, double server_latency_ms, double cache_timeout_sec) {
    mgr->server_latency_ms = server_latency_ms;
    mgr->cache_timeout_sec = cache_timeout_sec;
    mgr->getattr_count = 0;

    /* Initialize server files array */
    for (int i = 0; i < MAX_FILES; i++) {
        mgr->server_files[i].in_use = false;
    }

    /* Initialize cache array */
    for (int i = 0; i < MAX_FILES; i++) {
        mgr->cache[i].in_use = false;
    }
}

void nfs_create_file(nfs_attr_manager_t *mgr, const char *path, uint64_t size,
                     int mode, int uid, int gid) {
    double now = get_current_time();

    file_attributes_t attrs;
    attrs.size = size;
    attrs.mtime = now;
    attrs.atime = now;
    attrs.mode = mode;
    attrs.uid = uid;
    attrs.gid = gid;

    /* Store on server */
    server_setattr(mgr, path, &attrs);

    /* Also cache the attributes */
    int empty_slot = -1;
    for (int i = 0; i < MAX_FILES; i++) {
        if (mgr->cache[i].in_use && strcmp(mgr->cache[i].path, path) == 0) {
            /* Update existing cache entry */
            mgr->cache[i].attrs = attrs;
            mgr->cache[i].expires_at = now + mgr->cache_timeout_sec;
            return;
        }
        if (!mgr->cache[i].in_use && empty_slot < 0) {
            empty_slot = i;
        }
    }

    /* Create new cache entry */
    if (empty_slot >= 0) {
        strncpy(mgr->cache[empty_slot].path, path, MAX_PATH_LEN - 1);
        mgr->cache[empty_slot].path[MAX_PATH_LEN - 1] = '\\0';
        mgr->cache[empty_slot].attrs = attrs;
        mgr->cache[empty_slot].expires_at = now + mgr->cache_timeout_sec;
        mgr->cache[empty_slot].in_use = true;
    }
}

int nfs_get_attributes(nfs_attr_manager_t *mgr, const char *path, file_attributes_t *attrs_out) {
    double now = get_current_time();

    /* Check cache first */
    for (int i = 0; i < MAX_FILES; i++) {
        if (mgr->cache[i].in_use && strcmp(mgr->cache[i].path, path) == 0) {
            if (now < mgr->cache[i].expires_at) {
                /* Cache hit - return cached attributes */
                if (attrs_out) {
                    *attrs_out = mgr->cache[i].attrs;
                }
                return 0;
            }
            /* Cache expired - remove entry */
            mgr->cache[i].in_use = false;
            break;
        }
    }

    /* Cache miss or expired - fetch from server */
    file_attributes_t attrs;
    if (server_getattr(mgr, path, &attrs) != 0) {
        return -1;  /* Not found on server */
    }

    /* Cache the result */
    int empty_slot = -1;
    for (int i = 0; i < MAX_FILES; i++) {
        if (!mgr->cache[i].in_use) {
            empty_slot = i;
            break;
        }
    }

    if (empty_slot >= 0) {
        strncpy(mgr->cache[empty_slot].path, path, MAX_PATH_LEN - 1);
        mgr->cache[empty_slot].path[MAX_PATH_LEN - 1] = '\\0';
        mgr->cache[empty_slot].attrs = attrs;
        mgr->cache[empty_slot].expires_at = now + mgr->cache_timeout_sec;
        mgr->cache[empty_slot].in_use = true;
    }

    if (attrs_out) {
        *attrs_out = attrs;
    }
    return 0;
}

int nfs_get_size(nfs_attr_manager_t *mgr, const char *path, uint64_t *size_out) {
    file_attributes_t attrs;
    if (nfs_get_attributes(mgr, path, &attrs) != 0) {
        return -1;
    }
    if (size_out) {
        *size_out = attrs.size;
    }
    return 0;
}

int nfs_get_mtime(nfs_attr_manager_t *mgr, const char *path, double *mtime_out) {
    file_attributes_t attrs;
    if (nfs_get_attributes(mgr, path, &attrs) != 0) {
        return -1;
    }
    if (mtime_out) {
        *mtime_out = attrs.mtime;
    }
    return 0;
}

void nfs_invalidate(nfs_attr_manager_t *mgr, const char *path) {
    for (int i = 0; i < MAX_FILES; i++) {
        if (mgr->cache[i].in_use && strcmp(mgr->cache[i].path, path) == 0) {
            mgr->cache[i].in_use = false;
            return;
        }
    }
}

int nfs_get_getattr_count(nfs_attr_manager_t *mgr) {
    return mgr->getattr_count;
}
'''

def get_reference_answer():
    return REFERENCE_CODE


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_CODE)

if __name__ == "__main__":
    print(get_reference_answer())
