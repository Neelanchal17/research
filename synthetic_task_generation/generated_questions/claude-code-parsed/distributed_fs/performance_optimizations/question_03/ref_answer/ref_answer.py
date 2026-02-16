#!/usr/bin/env python3
"""Reference answer for Implement Read-ahead for Sequential File Access"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_CODE = '''
/* Note: find_file and server_read are provided by the test harness */

/* Helper function to find a cache entry for a path and block */
static cache_entry_t* find_cache_entry(read_manager_t *mgr, const char *path, int block_num) {
    for (int i = 0; i < MAX_CACHE_BLOCKS; i++) {
        if (mgr->cache[i].in_use &&
            mgr->cache[i].block_num == block_num &&
            strcmp(mgr->cache[i].path, path) == 0) {
            return &mgr->cache[i];
        }
    }
    return NULL;
}

/* Helper function to find an empty cache slot */
static cache_entry_t* find_empty_cache_slot(read_manager_t *mgr) {
    for (int i = 0; i < MAX_CACHE_BLOCKS; i++) {
        if (!mgr->cache[i].in_use) {
            return &mgr->cache[i];
        }
    }
    /* Evict oldest entry if no empty slot */
    double oldest_time = get_current_time();
    int oldest_idx = 0;
    for (int i = 0; i < MAX_CACHE_BLOCKS; i++) {
        if (mgr->cache[i].timestamp < oldest_time) {
            oldest_time = mgr->cache[i].timestamp;
            oldest_idx = i;
        }
    }
    if (mgr->cache[oldest_idx].data) {
        free(mgr->cache[oldest_idx].data);
        mgr->cache[oldest_idx].data = NULL;
    }
    mgr->cache[oldest_idx].in_use = false;
    return &mgr->cache[oldest_idx];
}

/* Cache a block of data */
static void cache_block(read_manager_t *mgr, const char *path, int block_num,
                        const unsigned char *data, size_t data_len) {
    cache_entry_t *entry = find_cache_entry(mgr, path, block_num);
    if (!entry) {
        entry = find_empty_cache_slot(mgr);
    }

    if (entry->data) {
        free(entry->data);
    }

    entry->data = malloc(data_len);
    if (entry->data) {
        memcpy(entry->data, data, data_len);
        entry->data_len = data_len;
        strncpy(entry->path, path, MAX_PATH_LEN - 1);
        entry->path[MAX_PATH_LEN - 1] = '\\0';
        entry->block_num = block_num;
        entry->timestamp = get_current_time();
        entry->in_use = true;
    }
}

/* Fetch and cache multiple blocks in one RPC */
static void fetch_and_cache_blocks(read_manager_t *mgr, server_file_t *file,
                                    int start_block, int num_blocks) {
    /* Find blocks that need fetching */
    int first_needed = -1;
    int last_needed = -1;

    for (int i = 0; i < num_blocks; i++) {
        int block_num = start_block + i;
        size_t block_offset = block_num * mgr->block_size;
        if (block_offset >= file->data_len) {
            break;
        }
        if (!find_cache_entry(mgr, file->path, block_num)) {
            if (first_needed < 0) {
                first_needed = block_num;
            }
            last_needed = block_num;
        }
    }

    if (first_needed < 0) {
        return;  /* All blocks already cached */
    }

    /* Batch fetch from first_needed to last_needed */
    size_t batch_offset = first_needed * mgr->block_size;
    size_t batch_length = (last_needed - first_needed + 1) * mgr->block_size;

    unsigned char *batch_data = malloc(batch_length);
    if (!batch_data) {
        return;
    }

    int bytes_read = server_read(mgr, file, batch_offset, batch_length, batch_data);
    if (bytes_read > 0) {
        /* Split into blocks and cache */
        for (int block_num = first_needed; block_num <= last_needed; block_num++) {
            size_t block_start = (block_num - first_needed) * mgr->block_size;
            if (block_start >= (size_t)bytes_read) {
                break;
            }
            size_t block_len = mgr->block_size;
            if (block_start + block_len > (size_t)bytes_read) {
                block_len = bytes_read - block_start;
            }
            cache_block(mgr, file->path, block_num, batch_data + block_start, block_len);
        }
    }

    free(batch_data);
}

/* Check if access is sequential */
static bool is_sequential(readahead_state_t *state, size_t offset) {
    if (state->last_length == 0) {
        return false;
    }
    return offset == state->last_offset + state->last_length;
}

/* Update read-ahead state */
static void update_readahead_state(readahead_state_t *state, size_t offset,
                                    size_t length, int max_readahead, bool was_sequential) {
    if (was_sequential) {
        state->sequential_count++;
        /* Double readahead size on each sequential read */
        state->readahead_size = state->readahead_size * 2;
        if (state->readahead_size > max_readahead) {
            state->readahead_size = max_readahead;
        }
    } else {
        state->sequential_count = 0;
        state->readahead_size = 4;  /* Start with 4 blocks */
    }

    state->last_offset = offset;
    state->last_length = length;
}

void read_manager_init(read_manager_t *mgr, double server_latency_ms,
                       size_t block_size, int max_readahead_blocks) {
    mgr->server_latency_ms = server_latency_ms;
    mgr->block_size = block_size;
    mgr->max_readahead_blocks = max_readahead_blocks;
    mgr->read_rpc_count = 0;
    mgr->bytes_read = 0;

    for (int i = 0; i < MAX_FILES; i++) {
        mgr->files[i].in_use = false;
        mgr->files[i].data = NULL;
        mgr->files[i].ra_state.last_offset = 0;
        mgr->files[i].ra_state.last_length = 0;
        mgr->files[i].ra_state.sequential_count = 0;
        mgr->files[i].ra_state.readahead_size = 4;
    }

    for (int i = 0; i < MAX_CACHE_BLOCKS; i++) {
        mgr->cache[i].in_use = false;
        mgr->cache[i].data = NULL;
    }
}

int create_file(read_manager_t *mgr, const char *path,
                const unsigned char *data, size_t data_len) {
    /* Check if file exists and remove it */
    server_file_t *existing = find_file(mgr, path);
    if (existing) {
        if (existing->data) {
            free(existing->data);
        }
        existing->in_use = false;

        /* Invalidate cache entries for this file */
        for (int i = 0; i < MAX_CACHE_BLOCKS; i++) {
            if (mgr->cache[i].in_use && strcmp(mgr->cache[i].path, path) == 0) {
                if (mgr->cache[i].data) {
                    free(mgr->cache[i].data);
                    mgr->cache[i].data = NULL;
                }
                mgr->cache[i].in_use = false;
            }
        }
    }

    /* Find empty slot */
    int slot = -1;
    for (int i = 0; i < MAX_FILES; i++) {
        if (!mgr->files[i].in_use) {
            slot = i;
            break;
        }
    }

    if (slot < 0) {
        return -1;  /* No available slot */
    }

    server_file_t *file = &mgr->files[slot];
    strncpy(file->path, path, MAX_PATH_LEN - 1);
    file->path[MAX_PATH_LEN - 1] = '\\0';

    file->data = malloc(data_len);
    if (!file->data) {
        return -1;
    }
    memcpy(file->data, data, data_len);
    file->data_len = data_len;
    file->in_use = true;

    /* Reset read-ahead state */
    file->ra_state.last_offset = 0;
    file->ra_state.last_length = 0;
    file->ra_state.sequential_count = 0;
    file->ra_state.readahead_size = 4;

    return 0;
}

int read_file(read_manager_t *mgr, const char *path, size_t offset,
              size_t length, unsigned char *out_buffer) {
    server_file_t *file = find_file(mgr, path);
    if (!file) {
        return -1;
    }

    if (offset >= file->data_len) {
        return 0;
    }

    size_t actual_length = length;
    if (offset + length > file->data_len) {
        actual_length = file->data_len - offset;
    }

    int start_block = offset / mgr->block_size;
    int end_block = (offset + actual_length + mgr->block_size - 1) / mgr->block_size;

    /* Check if this is a sequential access */
    bool seq = is_sequential(&file->ra_state, offset);

    /* Fetch blocks we need (that aren't cached) */
    for (int block_num = start_block; block_num < end_block; block_num++) {
        if (!find_cache_entry(mgr, path, block_num)) {
            fetch_and_cache_blocks(mgr, file, block_num, 1);
        }
    }

    /* If sequential, prefetch ahead */
    if (seq) {
        fetch_and_cache_blocks(mgr, file, end_block, file->ra_state.readahead_size);
    }

    /* Update read-ahead state */
    update_readahead_state(&file->ra_state, offset, actual_length,
                           mgr->max_readahead_blocks, seq);

    /* Assemble result from cache */
    size_t bytes_copied = 0;
    for (int block_num = start_block; block_num < end_block; block_num++) {
        cache_entry_t *entry = find_cache_entry(mgr, path, block_num);
        if (entry && entry->data) {
            size_t block_start_in_file = block_num * mgr->block_size;
            size_t copy_start = 0;
            size_t copy_len = entry->data_len;

            /* Handle partial first block */
            if (block_num == start_block && offset > block_start_in_file) {
                copy_start = offset - block_start_in_file;
                copy_len -= copy_start;
            }

            /* Handle partial last block */
            if (bytes_copied + copy_len > actual_length) {
                copy_len = actual_length - bytes_copied;
            }

            if (copy_start < entry->data_len && copy_len > 0) {
                memcpy(out_buffer + bytes_copied, entry->data + copy_start, copy_len);
                bytes_copied += copy_len;
            }
        }
    }

    return (int)bytes_copied;
}

int get_read_rpc_count(read_manager_t *mgr) {
    return mgr->read_rpc_count;
}

size_t get_bytes_read(read_manager_t *mgr) {
    return mgr->bytes_read;
}
'''

def get_reference_answer():
    return REFERENCE_CODE


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_CODE)

if __name__ == "__main__":
    print(get_reference_answer())
