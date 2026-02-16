#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 8: Add Multi-Path I/O Support
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
static int find_path(struct multipath_io *mp, const char *path_id) {
    for (int i = 0; i < mp->path_count; i++) {
        if (mp->paths[i].active && strcmp(mp->paths[i].path_id, path_id) == 0) {
            return i;
        }
    }
    return -1;
}

void mpio_init(struct multipath_io *mp, int policy) {
    mp->path_count = 0;
    mp->policy = policy;
    mp->rr_index = 0;
    for (int i = 0; i < MAX_PATHS; i++) {
        mp->paths[i].active = false;
    }
}

bool mpio_add_path(struct multipath_io *mp, const char *path_id) {
    if (mp->path_count >= MAX_PATHS) return false;

    int idx = mp->path_count++;
    strncpy(mp->paths[idx].path_id, path_id, MAX_ID_LEN - 1);
    mp->paths[idx].path_id[MAX_ID_LEN - 1] = '\\0';
    mp->paths[idx].priority = idx;
    mp->paths[idx].healthy = true;
    mp->paths[idx].queue_depth = 0;
    mp->paths[idx].bytes_transferred = 0;
    mp->paths[idx].io_count = 0;
    mp->paths[idx].active = true;

    return true;
}

bool mpio_remove_path(struct multipath_io *mp, const char *path_id) {
    int idx = find_path(mp, path_id);
    if (idx < 0) return false;

    /* Shift remaining paths */
    for (int i = idx; i < mp->path_count - 1; i++) {
        mp->paths[i] = mp->paths[i + 1];
    }
    mp->path_count--;
    return true;
}

void mpio_set_path_priority(struct multipath_io *mp, const char *path_id,
                            int priority) {
    int idx = find_path(mp, path_id);
    if (idx >= 0) {
        mp->paths[idx].priority = priority;
    }
}

const char* mpio_select_path(struct multipath_io *mp) {
    if (mp->path_count == 0) return NULL;

    if (mp->policy == POLICY_ROUND_ROBIN) {
        /* Find next healthy path */
        for (int i = 0; i < mp->path_count; i++) {
            int idx = (mp->rr_index + i) % mp->path_count;
            if (mp->paths[idx].active && mp->paths[idx].healthy) {
                mp->rr_index = (idx + 1) % mp->path_count;
                return mp->paths[idx].path_id;
            }
        }
    } else if (mp->policy == POLICY_FAILOVER) {
        /* Find highest priority healthy path */
        int best_idx = -1;
        int best_priority = INT_MAX;
        for (int i = 0; i < mp->path_count; i++) {
            if (mp->paths[i].active && mp->paths[i].healthy &&
                mp->paths[i].priority < best_priority) {
                best_priority = mp->paths[i].priority;
                best_idx = i;
            }
        }
        if (best_idx >= 0) {
            return mp->paths[best_idx].path_id;
        }
    } else if (mp->policy == POLICY_LEAST_QUEUE) {
        int best_idx = -1;
        int min_depth = INT_MAX;
        for (int i = 0; i < mp->path_count; i++) {
            if (mp->paths[i].active && mp->paths[i].healthy &&
                mp->paths[i].queue_depth < min_depth) {
                min_depth = mp->paths[i].queue_depth;
                best_idx = i;
            }
        }
        if (best_idx >= 0) {
            return mp->paths[best_idx].path_id;
        }
    }

    return NULL;
}

void mpio_mark_path_failed(struct multipath_io *mp, const char *path_id) {
    int idx = find_path(mp, path_id);
    if (idx >= 0) {
        mp->paths[idx].healthy = false;
    }
}

void mpio_mark_path_healthy(struct multipath_io *mp, const char *path_id) {
    int idx = find_path(mp, path_id);
    if (idx >= 0) {
        mp->paths[idx].healthy = true;
    }
}

int mpio_get_active_paths(struct multipath_io *mp, char out_ids[][MAX_ID_LEN],
                          int max_ids) {
    int count = 0;
    for (int i = 0; i < mp->path_count && count < max_ids; i++) {
        if (mp->paths[i].active && mp->paths[i].healthy) {
            strncpy(out_ids[count], mp->paths[i].path_id, MAX_ID_LEN - 1);
            out_ids[count][MAX_ID_LEN - 1] = '\\0';
            count++;
        }
    }
    return count;
}

void mpio_get_path_stats(struct multipath_io *mp, const char *path_id,
                         uint64_t *out_bytes, int *out_ios) {
    int idx = find_path(mp, path_id);
    if (idx >= 0) {
        *out_bytes = mp->paths[idx].bytes_transferred;
        *out_ios = mp->paths[idx].io_count;
    } else {
        *out_bytes = 0;
        *out_ios = 0;
    }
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
