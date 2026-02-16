#!/usr/bin/env python3
"""Reference answer for Implement Adaptive Cache Timeout Based on Access Patterns"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_CODE = '''
/* Helper: find cache entry by path */
static cache_entry_t* find_cache_entry(adaptive_cache_t *cache, const char *path) {
    for (int i = 0; i < MAX_CACHE_ENTRIES; i++) {
        if (cache->cache[i].in_use && strcmp(cache->cache[i].path, path) == 0) {
            return &cache->cache[i];
        }
    }
    return NULL;
}

/* Helper: find or create access history entry */
static access_history_t* find_or_create_history(adaptive_cache_t *cache, const char *path) {
    /* First try to find existing */
    for (int i = 0; i < MAX_HISTORY_ENTRIES; i++) {
        if (cache->access_history[i].in_use &&
            strcmp(cache->access_history[i].path, path) == 0) {
            return &cache->access_history[i];
        }
    }
    /* Create new entry */
    for (int i = 0; i < MAX_HISTORY_ENTRIES; i++) {
        if (!cache->access_history[i].in_use) {
            cache->access_history[i].in_use = true;
            strncpy(cache->access_history[i].path, path, MAX_PATH_LEN - 1);
            cache->access_history[i].path[MAX_PATH_LEN - 1] = '\\0';
            cache->access_history[i].access_count = 0;
            cache->access_history[i].last_timeout = cache->initial_timeout_sec;
            return &cache->access_history[i];
        }
    }
    return NULL;
}

/* Helper: find server data by path */
static server_entry_t* find_server_data(adaptive_cache_t *cache, const char *path) {
    for (int i = 0; i < MAX_CACHE_ENTRIES; i++) {
        if (cache->server_data[i].in_use &&
            strcmp(cache->server_data[i].path, path) == 0) {
            return &cache->server_data[i];
        }
    }
    return NULL;
}

/* Helper: calculate adaptive timeout */
static double calculate_adaptive_timeout(adaptive_cache_t *cache, const char *path, bool is_hit) {
    access_history_t *history = find_or_create_history(cache, path);
    cache_entry_t *entry = find_cache_entry(cache, path);

    double prev_timeout;
    if (history && history->access_count > 0) {
        prev_timeout = history->last_timeout;
    } else if (entry) {
        prev_timeout = entry->timeout;
    } else {
        return cache->initial_timeout_sec;
    }

    double new_timeout;
    if (is_hit) {
        /* Cache hit - increase timeout (file is frequently accessed) */
        new_timeout = prev_timeout * 1.5;
    } else {
        /* Cache miss - decrease timeout */
        new_timeout = prev_timeout * 0.75;
    }

    /* Bound within limits */
    if (new_timeout < cache->min_timeout_sec) {
        new_timeout = cache->min_timeout_sec;
    }
    if (new_timeout > cache->max_timeout_sec) {
        new_timeout = cache->max_timeout_sec;
    }

    return new_timeout;
}

void cache_init(adaptive_cache_t *cache, double server_latency_ms,
                double min_timeout_sec, double max_timeout_sec,
                double initial_timeout_sec) {
    cache->server_latency_ms = server_latency_ms;
    cache->min_timeout_sec = min_timeout_sec;
    cache->max_timeout_sec = max_timeout_sec;
    cache->initial_timeout_sec = initial_timeout_sec;
    cache->cache_hits = 0;
    cache->cache_misses = 0;

    for (int i = 0; i < MAX_CACHE_ENTRIES; i++) {
        cache->cache[i].in_use = false;
        cache->server_data[i].in_use = false;
    }
    for (int i = 0; i < MAX_HISTORY_ENTRIES; i++) {
        cache->access_history[i].in_use = false;
    }
}

void set_server_data(adaptive_cache_t *cache, const char *path, const char *data) {
    /* Find existing or empty slot */
    server_entry_t *entry = find_server_data(cache, path);
    if (!entry) {
        for (int i = 0; i < MAX_CACHE_ENTRIES; i++) {
            if (!cache->server_data[i].in_use) {
                entry = &cache->server_data[i];
                break;
            }
        }
    }

    if (entry) {
        entry->in_use = true;
        strncpy(entry->path, path, MAX_PATH_LEN - 1);
        entry->path[MAX_PATH_LEN - 1] = '\\0';
        strncpy(entry->data, data, MAX_DATA_LEN - 1);
        entry->data[MAX_DATA_LEN - 1] = '\\0';
    }
}

int cache_get(adaptive_cache_t *cache, const char *path, char *data_out) {
    double now = get_current_time();

    /* Check cache first */
    cache_entry_t *entry = find_cache_entry(cache, path);
    if (entry && now < entry->expires_at) {
        /* Cache hit */
        cache->cache_hits++;
        entry->access_count++;
        entry->last_access = now;

        /* Extend timeout for frequently accessed files */
        double new_timeout = calculate_adaptive_timeout(cache, path, true);
        entry->timeout = new_timeout;
        entry->expires_at = now + new_timeout;

        /* Update history */
        access_history_t *history = find_or_create_history(cache, path);
        if (history) {
            history->access_count = entry->access_count;
            history->last_timeout = new_timeout;
        }

        strcpy(data_out, entry->data);
        return 0;
    }

    /* Cache expired - save history before removing */
    if (entry) {
        access_history_t *history = find_or_create_history(cache, path);
        if (history) {
            history->access_count = entry->access_count;
            history->last_timeout = entry->timeout;
        }
        entry->in_use = false;
        entry = NULL;
    }

    /* Cache miss */
    cache->cache_misses++;

    /* Fetch from server */
    server_entry_t *server = find_server_data(cache, path);
    if (!server) {
        return -1;  /* Not found on server */
    }

    /* Simulate server latency */
    usleep((useconds_t)(cache->server_latency_ms * 1000));

    /* Get history for previous count */
    access_history_t *history = find_or_create_history(cache, path);
    int prev_count = history ? history->access_count : 0;

    /* Calculate timeout */
    double timeout = calculate_adaptive_timeout(cache, path, false);

    /* Find empty cache slot */
    for (int i = 0; i < MAX_CACHE_ENTRIES; i++) {
        if (!cache->cache[i].in_use) {
            entry = &cache->cache[i];
            break;
        }
    }

    if (entry) {
        entry->in_use = true;
        strncpy(entry->path, path, MAX_PATH_LEN - 1);
        entry->path[MAX_PATH_LEN - 1] = '\\0';
        strncpy(entry->data, server->data, MAX_DATA_LEN - 1);
        entry->data[MAX_DATA_LEN - 1] = '\\0';
        entry->expires_at = now + timeout;
        entry->timeout = timeout;
        entry->access_count = prev_count + 1;
        entry->last_access = now;

        /* Update history */
        if (history) {
            history->access_count = prev_count + 1;
            history->last_timeout = timeout;
        }
    }

    strcpy(data_out, server->data);
    return 0;
}

double get_timeout(adaptive_cache_t *cache, const char *path) {
    cache_entry_t *entry = find_cache_entry(cache, path);
    if (entry) {
        return entry->timeout;
    }

    /* Check history */
    for (int i = 0; i < MAX_HISTORY_ENTRIES; i++) {
        if (cache->access_history[i].in_use &&
            strcmp(cache->access_history[i].path, path) == 0) {
            return cache->access_history[i].last_timeout;
        }
    }

    return cache->initial_timeout_sec;
}

void get_stats(adaptive_cache_t *cache, int *cache_hits, int *cache_misses, double *hit_rate) {
    *cache_hits = cache->cache_hits;
    *cache_misses = cache->cache_misses;
    int total = cache->cache_hits + cache->cache_misses;
    *hit_rate = total > 0 ? (double)cache->cache_hits / total : 0.0;
}
'''

def get_reference_answer():
    return REFERENCE_CODE


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_CODE)

if __name__ == "__main__":
    print(get_reference_answer())
