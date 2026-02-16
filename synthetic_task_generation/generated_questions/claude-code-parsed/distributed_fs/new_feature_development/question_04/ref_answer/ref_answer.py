#!/usr/bin/env python3
"""Reference answer for Client-Side Deduplication Implementation"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_CODE = '''
/* Helper function to find a chunk by fingerprint */
static int find_chunk_by_fingerprint(dedup_manager_t *mgr, const char *fingerprint) {
    for (int i = 0; i < MAX_CHUNKS; i++) {
        if (mgr->chunks[i].in_use &&
            strcmp(mgr->chunks[i].fingerprint, fingerprint) == 0) {
            return i;
        }
    }
    return -1;
}

/* Helper function to find a manifest by inode */
static int find_manifest_by_inode(dedup_manager_t *mgr, int inode_num) {
    for (int i = 0; i < MAX_MANIFESTS; i++) {
        if (mgr->manifests[i].in_use &&
            mgr->manifests[i].inode_num == inode_num) {
            return i;
        }
    }
    return -1;
}

void dedup_manager_init(dedup_manager_t *mgr, int min_chunk_size,
                        int max_chunk_size, int target_chunk_size) {
    mgr->min_chunk_size = min_chunk_size;
    mgr->max_chunk_size = max_chunk_size;
    mgr->target_chunk_size = target_chunk_size;
    mgr->chunk_count = 0;
    mgr->manifest_count = 0;
    mgr->total_logical_bytes = 0;
    mgr->total_physical_bytes = 0;

    for (int i = 0; i < MAX_CHUNKS; i++) {
        mgr->chunks[i].in_use = false;
    }
    for (int i = 0; i < MAX_MANIFESTS; i++) {
        mgr->manifests[i].in_use = false;
    }
}

int compute_fingerprint(const unsigned char *data, size_t len, char *fp_out) {
    unsigned char hash[32];
    sha256_hash(data, len, hash);

    /* Convert to hex string */
    for (int i = 0; i < 32; i++) {
        sprintf(fp_out + i * 2, "%02x", hash[i]);
    }
    fp_out[64] = '\\0';
    return 0;
}

int chunk_data(dedup_manager_t *mgr, const unsigned char *data, size_t len,
               chunk_t *chunks_out, int max_chunks) {
    if (len == 0) {
        return 0;
    }

    int num_chunks = 0;
    size_t start = 0;
    size_t pos = mgr->min_chunk_size;

    /* Rolling hash parameters */
    const uint32_t PRIME = 31;
    const uint32_t MOD = (1 << 24) - 1;
    const uint32_t BOUNDARY_MASK = (1 << 13) - 1;

    while (start < len && num_chunks < max_chunks) {
        if (pos >= len) {
            /* Last chunk */
            size_t chunk_size = len - start;
            if (chunk_size > MAX_CHUNK_DATA) chunk_size = MAX_CHUNK_DATA;

            memcpy(chunks_out[num_chunks].data, data + start, chunk_size);
            chunks_out[num_chunks].size = chunk_size;
            compute_fingerprint(data + start, chunk_size, chunks_out[num_chunks].fingerprint);
            chunks_out[num_chunks].ref_count = 0;
            chunks_out[num_chunks].in_use = false;
            num_chunks++;
            break;
        }

        /* Check if we've hit max chunk size */
        if ((int)(pos - start) >= mgr->max_chunk_size) {
            size_t chunk_size = pos - start;
            if (chunk_size > MAX_CHUNK_DATA) chunk_size = MAX_CHUNK_DATA;

            memcpy(chunks_out[num_chunks].data, data + start, chunk_size);
            chunks_out[num_chunks].size = chunk_size;
            compute_fingerprint(data + start, chunk_size, chunks_out[num_chunks].fingerprint);
            chunks_out[num_chunks].ref_count = 0;
            chunks_out[num_chunks].in_use = false;
            num_chunks++;
            start = pos;
            pos = start + mgr->min_chunk_size;
            continue;
        }

        /* Check for boundary using rolling hash */
        if ((int)(pos - start) >= mgr->min_chunk_size) {
            size_t window_start = (pos > 32) ? pos - 32 : 0;
            uint32_t h = 0;
            for (size_t i = window_start; i < pos; i++) {
                h = (h * PRIME + data[i]) & MOD;
            }

            if ((h & BOUNDARY_MASK) == 0) {
                size_t chunk_size = pos - start;
                if (chunk_size > MAX_CHUNK_DATA) chunk_size = MAX_CHUNK_DATA;

                memcpy(chunks_out[num_chunks].data, data + start, chunk_size);
                chunks_out[num_chunks].size = chunk_size;
                compute_fingerprint(data + start, chunk_size, chunks_out[num_chunks].fingerprint);
                chunks_out[num_chunks].ref_count = 0;
                chunks_out[num_chunks].in_use = false;
                num_chunks++;
                start = pos;
                pos = start + mgr->min_chunk_size;
                continue;
            }
        }

        pos++;
    }

    return num_chunks;
}

int query_existing_chunks(dedup_manager_t *mgr, char fingerprints[][65],
                          int count, bool *exists_out) {
    for (int i = 0; i < count; i++) {
        exists_out[i] = (find_chunk_by_fingerprint(mgr, fingerprints[i]) >= 0);
    }
    return 0;
}

int store_chunks(dedup_manager_t *mgr, chunk_t *chunks, int count) {
    int newly_stored = 0;

    for (int i = 0; i < count; i++) {
        int existing_idx = find_chunk_by_fingerprint(mgr, chunks[i].fingerprint);

        if (existing_idx >= 0) {
            /* Increment reference count for existing chunk */
            mgr->chunks[existing_idx].ref_count++;
        } else {
            /* Find empty slot and store new chunk */
            int slot = -1;
            for (int j = 0; j < MAX_CHUNKS; j++) {
                if (!mgr->chunks[j].in_use) {
                    slot = j;
                    break;
                }
            }

            if (slot < 0) {
                return -1;  /* No space */
            }

            strncpy(mgr->chunks[slot].fingerprint, chunks[i].fingerprint, FINGERPRINT_LEN);
            memcpy(mgr->chunks[slot].data, chunks[i].data, chunks[i].size);
            mgr->chunks[slot].size = chunks[i].size;
            mgr->chunks[slot].ref_count = 1;
            mgr->chunks[slot].in_use = true;
            mgr->chunk_count++;
            mgr->total_physical_bytes += chunks[i].size;
            newly_stored++;
        }
    }

    return newly_stored;
}

int store_file(dedup_manager_t *mgr, int inode_num,
               const unsigned char *data, size_t len,
               file_manifest_t *manifest_out, size_t *bytes_stored_out) {
    /* If file exists, delete it first */
    int existing = find_manifest_by_inode(mgr, inode_num);
    if (existing >= 0) {
        delete_file(mgr, inode_num);
    }

    /* Chunk the data */
    chunk_t temp_chunks[MAX_MANIFEST_CHUNKS];
    int num_chunks = chunk_data(mgr, data, len, temp_chunks, MAX_MANIFEST_CHUNKS);
    if (num_chunks < 0) {
        return -1;
    }

    /* Check which chunks already exist */
    char fingerprints[MAX_MANIFEST_CHUNKS][65];
    bool exists[MAX_MANIFEST_CHUNKS];
    for (int i = 0; i < num_chunks; i++) {
        strncpy(fingerprints[i], temp_chunks[i].fingerprint, 65);
    }
    query_existing_chunks(mgr, fingerprints, num_chunks, exists);

    /* Calculate bytes to store */
    size_t bytes_to_store = 0;
    for (int i = 0; i < num_chunks; i++) {
        if (!exists[i]) {
            bytes_to_store += temp_chunks[i].size;
        }
    }

    /* Store all chunks */
    if (store_chunks(mgr, temp_chunks, num_chunks) < 0) {
        return -1;
    }

    /* Find slot for manifest */
    int manifest_slot = -1;
    for (int i = 0; i < MAX_MANIFESTS; i++) {
        if (!mgr->manifests[i].in_use) {
            manifest_slot = i;
            break;
        }
    }
    if (manifest_slot < 0) {
        return -1;
    }

    /* Create manifest */
    file_manifest_t *manifest = &mgr->manifests[manifest_slot];
    manifest->inode_num = inode_num;
    manifest->chunk_count = num_chunks;
    manifest->total_size = len;
    manifest->created_at = get_current_time();
    manifest->in_use = true;

    for (int i = 0; i < num_chunks; i++) {
        strncpy(manifest->chunks[i], temp_chunks[i].fingerprint, FINGERPRINT_LEN);
    }

    mgr->manifest_count++;
    mgr->total_logical_bytes += len;

    /* Copy manifest to output */
    if (manifest_out) {
        *manifest_out = *manifest;
    }
    if (bytes_stored_out) {
        *bytes_stored_out = bytes_to_store;
    }

    return 0;
}

int retrieve_file(dedup_manager_t *mgr, int inode_num,
                  unsigned char *data_out, size_t max_len, size_t *len_out) {
    int manifest_idx = find_manifest_by_inode(mgr, inode_num);
    if (manifest_idx < 0) {
        return -1;
    }

    file_manifest_t *manifest = &mgr->manifests[manifest_idx];
    size_t offset = 0;

    for (int i = 0; i < manifest->chunk_count; i++) {
        int chunk_idx = find_chunk_by_fingerprint(mgr, manifest->chunks[i]);
        if (chunk_idx < 0) {
            return -1;  /* Corrupted manifest */
        }

        chunk_t *chunk = &mgr->chunks[chunk_idx];
        if (offset + chunk->size > max_len) {
            return -1;  /* Buffer too small */
        }

        memcpy(data_out + offset, chunk->data, chunk->size);
        offset += chunk->size;
    }

    if (len_out) {
        *len_out = offset;
    }
    return 0;
}

int delete_file(dedup_manager_t *mgr, int inode_num) {
    int manifest_idx = find_manifest_by_inode(mgr, inode_num);
    if (manifest_idx < 0) {
        return -1;
    }

    file_manifest_t *manifest = &mgr->manifests[manifest_idx];

    /* Decrement reference counts */
    for (int i = 0; i < manifest->chunk_count; i++) {
        int chunk_idx = find_chunk_by_fingerprint(mgr, manifest->chunks[i]);
        if (chunk_idx >= 0) {
            mgr->chunks[chunk_idx].ref_count--;
        }
    }

    mgr->total_logical_bytes -= manifest->total_size;
    manifest->in_use = false;
    mgr->manifest_count--;

    return 0;
}

int get_chunk(dedup_manager_t *mgr, const char *fingerprint, chunk_t *chunk_out) {
    int idx = find_chunk_by_fingerprint(mgr, fingerprint);
    if (idx < 0) {
        return -1;
    }

    if (chunk_out) {
        *chunk_out = mgr->chunks[idx];
    }
    return 0;
}

int garbage_collect(dedup_manager_t *mgr) {
    int removed = 0;

    for (int i = 0; i < MAX_CHUNKS; i++) {
        if (mgr->chunks[i].in_use && mgr->chunks[i].ref_count <= 0) {
            mgr->total_physical_bytes -= mgr->chunks[i].size;
            mgr->chunks[i].in_use = false;
            mgr->chunk_count--;
            removed++;
        }
    }

    return removed;
}

int get_dedup_stats(dedup_manager_t *mgr, dedup_stats_t *stats_out) {
    if (!stats_out) {
        return -1;
    }

    stats_out->total_chunks = mgr->chunk_count;
    stats_out->total_files = mgr->manifest_count;
    stats_out->total_logical_size = mgr->total_logical_bytes;
    stats_out->total_physical_size = mgr->total_physical_bytes;

    if (mgr->total_physical_bytes > 0) {
        stats_out->dedup_ratio = (double)mgr->total_logical_bytes / (double)mgr->total_physical_bytes;
    } else {
        stats_out->dedup_ratio = 1.0;
    }

    return 0;
}
'''

def get_reference_answer():
    return REFERENCE_CODE


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_CODE)

if __name__ == "__main__":
    print(get_reference_answer())
