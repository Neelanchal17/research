#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 8: Block-Level Deduplication

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
/* Simple hash function for blocks */
void compute_hash(const void *data, size_t size, uint8_t *hash) {
    /* Simple djb2-style hash spread across hash bytes */
    memset(hash, 0, HASH_SIZE);
    const uint8_t *bytes = (const uint8_t *)data;
    uint64_t h1 = 5381;
    uint64_t h2 = 5381;
    uint64_t h3 = 5381;
    uint64_t h4 = 5381;

    for (size_t i = 0; i < size; i++) {
        h1 = ((h1 << 5) + h1) ^ bytes[i];
        h2 = ((h2 << 7) + h2) ^ bytes[i];
        h3 = ((h3 << 3) + h3) ^ bytes[i];
        h4 = ((h4 << 11) + h4) ^ bytes[i];
    }

    memcpy(hash, &h1, 8);
    memcpy(hash + 8, &h2, 8);
    memcpy(hash + 16, &h3, 8);
    memcpy(hash + 24, &h4, 8);
}

/* Find file by inode */
static dedup_file_t* find_file(dedup_system_t *ds, int inode) {
    for (int i = 0; i < MAX_FILES; i++) {
        if (ds->files[i].in_use && ds->files[i].inode == inode) {
            return &ds->files[i];
        }
    }
    return NULL;
}

/* Find unique block by hash */
static int find_block_by_hash(dedup_system_t *ds, uint8_t *hash) {
    for (int i = 0; i < MAX_UNIQUE_BLOCKS; i++) {
        if (ds->blocks[i].in_use && memcmp(ds->blocks[i].hash, hash, HASH_SIZE) == 0) {
            return i;
        }
    }
    return -1;
}

/* Find free unique block slot */
static int find_free_block(dedup_system_t *ds) {
    for (int i = 0; i < MAX_UNIQUE_BLOCKS; i++) {
        if (!ds->blocks[i].in_use) {
            return i;
        }
    }
    return -1;
}

/* Find free file slot */
static dedup_file_t* find_free_file(dedup_system_t *ds) {
    for (int i = 0; i < MAX_FILES; i++) {
        if (!ds->files[i].in_use) {
            return &ds->files[i];
        }
    }
    return NULL;
}

/* Initialize dedup system */
void dedup_init(dedup_system_t *ds) {
    memset(ds, 0, sizeof(dedup_system_t));
    ds->unique_block_count = 0;
    ds->total_logical_blocks = 0;
}

/* Write block to file. Deduplicates if identical block exists. */
int dedup_write_block(dedup_system_t *ds, int inode, int block_idx,
                      const void *data) {
    if (block_idx >= MAX_BLOCKS_PER_FILE) {
        return -1;
    }

    dedup_file_t *file = find_file(ds, inode);
    if (!file) {
        file = find_free_file(ds);
        if (!file) {
            return -1;
        }
        file->inode = inode;
        file->block_count = 0;
        file->in_use = true;
        for (int i = 0; i < MAX_BLOCKS_PER_FILE; i++) {
            file->block_refs[i] = -1;
        }
    }

    /* Compute hash of new data */
    uint8_t hash[HASH_SIZE];
    compute_hash(data, BLOCK_SIZE, hash);

    /* Check if this block already exists */
    int existing_idx = find_block_by_hash(ds, hash);

    /* If block already assigned at this position, decrement old ref */
    if (block_idx < file->block_count && file->block_refs[block_idx] >= 0) {
        int old_idx = file->block_refs[block_idx];
        ds->blocks[old_idx].ref_count--;
        if (ds->blocks[old_idx].ref_count == 0) {
            ds->blocks[old_idx].in_use = false;
            ds->unique_block_count--;
        }
    }

    if (existing_idx >= 0) {
        /* Deduplication: use existing block */
        ds->blocks[existing_idx].ref_count++;
        file->block_refs[block_idx] = existing_idx;
    } else {
        /* Create new unique block */
        int new_idx = find_free_block(ds);
        if (new_idx < 0) {
            return -1;
        }

        memcpy(ds->blocks[new_idx].hash, hash, HASH_SIZE);
        memcpy(ds->blocks[new_idx].data, data, BLOCK_SIZE);
        ds->blocks[new_idx].ref_count = 1;
        ds->blocks[new_idx].in_use = true;
        ds->unique_block_count++;

        file->block_refs[block_idx] = new_idx;
    }

    if (block_idx >= file->block_count) {
        file->block_count = block_idx + 1;
        ds->total_logical_blocks++;
    }

    return 0;
}

/* Read block from file. Returns 0 on success, -1 if not found */
int dedup_read_block(dedup_system_t *ds, int inode, int block_idx,
                     void *data) {
    dedup_file_t *file = find_file(ds, inode);
    if (!file || block_idx >= file->block_count) {
        return -1;
    }

    int block_ref = file->block_refs[block_idx];
    if (block_ref < 0 || !ds->blocks[block_ref].in_use) {
        return -1;
    }

    memcpy(data, ds->blocks[block_ref].data, BLOCK_SIZE);
    return 0;
}

/* Delete file and decrement reference counts */
int dedup_delete_file(dedup_system_t *ds, int inode) {
    dedup_file_t *file = find_file(ds, inode);
    if (!file) {
        return -1;
    }

    /* Decrement reference counts for all blocks */
    for (int i = 0; i < file->block_count; i++) {
        int block_ref = file->block_refs[i];
        if (block_ref >= 0 && ds->blocks[block_ref].in_use) {
            ds->blocks[block_ref].ref_count--;
            if (ds->blocks[block_ref].ref_count == 0) {
                ds->blocks[block_ref].in_use = false;
                ds->unique_block_count--;
            }
            ds->total_logical_blocks--;
        }
    }

    file->in_use = false;
    return 0;
}

/* Get deduplication ratio (logical/physical) */
double dedup_get_ratio(dedup_system_t *ds) {
    if (ds->unique_block_count == 0) {
        return 1.0;
    }
    return (double)ds->total_logical_blocks / (double)ds->unique_block_count;
}

/* Get count of unique blocks */
int dedup_unique_count(dedup_system_t *ds) {
    return ds->unique_block_count;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
