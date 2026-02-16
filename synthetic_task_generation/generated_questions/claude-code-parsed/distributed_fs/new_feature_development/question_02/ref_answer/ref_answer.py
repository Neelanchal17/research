#!/usr/bin/env python3
"""Reference answer for File Versioning with Version Vectors Implementation"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_CODE = '''
/* Helper to find file by inode */
static versioned_file_t* find_file(versioned_fs_t *vfs, uint32_t inode_num) {
    for (int i = 0; i < MAX_FILES; i++) {
        if (vfs->files[i].in_use && vfs->files[i].inode_num == inode_num) {
            return &vfs->files[i];
        }
    }
    return NULL;
}

/* Helper to find empty file slot */
static versioned_file_t* find_empty_slot(versioned_fs_t *vfs) {
    for (int i = 0; i < MAX_FILES; i++) {
        if (!vfs->files[i].in_use) {
            return &vfs->files[i];
        }
    }
    return NULL;
}

/* Merge two version vectors */
static void vv_merge(version_vector_t *dst, version_vector_t *src) {
    for (int i = 0; i < src->num_replicas; i++) {
        int idx = vv_get_or_add_replica(dst, src->replica_ids[i]);
        if (idx >= 0 && src->counters[i] > dst->counters[idx]) {
            dst->counters[idx] = src->counters[i];
        }
    }
}

void vfs_init(versioned_fs_t *vfs, const char *replica_id) {
    memset(vfs, 0, sizeof(versioned_fs_t));
    strncpy(vfs->replica_id, replica_id, MAX_REPLICA_ID - 1);
    vfs->file_count = 0;
    for (int i = 0; i < MAX_FILES; i++) {
        vfs->files[i].in_use = false;
    }
}

int vfs_create_file(versioned_fs_t *vfs, uint32_t inode_num,
                    const uint8_t *data, size_t data_len, file_version_t *version_out) {
    versioned_file_t *file = find_empty_slot(vfs);
    if (!file || data_len > MAX_DATA_SIZE) {
        return -1;
    }

    file->inode_num = inode_num;
    file->in_use = true;
    file->version_count = 1;
    vfs->file_count++;

    file_version_t *v = &file->versions[0];
    memset(v, 0, sizeof(file_version_t));
    v->version_id = 1;
    v->vector.num_replicas = 0;
    int idx = vv_get_or_add_replica(&v->vector, vfs->replica_id);
    v->vector.counters[idx] = 1;
    memcpy(v->data, data, data_len);
    v->data_len = data_len;
    v->created_at = get_current_time();
    strncpy(v->created_by, vfs->replica_id, MAX_REPLICA_ID - 1);
    v->valid = true;

    if (version_out) {
        *version_out = *v;
    }
    return 0;
}

int vfs_update_file(versioned_fs_t *vfs, uint32_t inode_num,
                    const uint8_t *data, size_t data_len, file_version_t *version_out) {
    versioned_file_t *file = find_file(vfs, inode_num);
    if (!file || file->version_count >= MAX_VERSIONS_PER_FILE || data_len > MAX_DATA_SIZE) {
        return -1;
    }

    file_version_t *current = &file->versions[file->version_count - 1];
    file_version_t *v = &file->versions[file->version_count];
    memset(v, 0, sizeof(file_version_t));

    /* Copy and increment version vector */
    v->vector = current->vector;
    int idx = vv_get_or_add_replica(&v->vector, vfs->replica_id);
    if (idx >= 0) {
        v->vector.counters[idx]++;
    }

    v->version_id = current->version_id + 1;
    memcpy(v->data, data, data_len);
    v->data_len = data_len;
    v->created_at = get_current_time();
    strncpy(v->created_by, vfs->replica_id, MAX_REPLICA_ID - 1);
    v->valid = true;

    file->version_count++;

    if (version_out) {
        *version_out = *v;
    }
    return 0;
}

int vfs_get_current_version(versioned_fs_t *vfs, uint32_t inode_num, file_version_t *version_out) {
    versioned_file_t *file = find_file(vfs, inode_num);
    if (!file || file->version_count == 0) {
        return -1;
    }
    if (version_out) {
        *version_out = file->versions[file->version_count - 1];
    }
    return 0;
}

int vfs_get_version_count(versioned_fs_t *vfs, uint32_t inode_num) {
    versioned_file_t *file = find_file(vfs, inode_num);
    if (!file) {
        return 0;
    }
    return file->version_count;
}

int vfs_compare_versions(version_vector_t *v1, version_vector_t *v2) {
    bool v1_greater = false;
    bool v2_greater = false;

    /* Check all replicas in v1 */
    for (int i = 0; i < v1->num_replicas; i++) {
        int c1 = v1->counters[i];
        int c2 = vv_get_counter(v2, v1->replica_ids[i]);
        if (c1 > c2) v1_greater = true;
        if (c2 > c1) v2_greater = true;
    }

    /* Check replicas in v2 that might not be in v1 */
    for (int i = 0; i < v2->num_replicas; i++) {
        int c2 = v2->counters[i];
        int c1 = vv_get_counter(v1, v2->replica_ids[i]);
        if (c1 > c2) v1_greater = true;
        if (c2 > c1) v2_greater = true;
    }

    if (v1_greater && v2_greater) {
        return VR_CONCURRENT;
    } else if (v1_greater) {
        return VR_DOMINATES;
    } else if (v2_greater) {
        return VR_DOMINATED;
    }
    return VR_EQUAL;
}

int vfs_receive_remote_version(versioned_fs_t *vfs, uint32_t inode_num,
                               file_version_t *remote_version,
                               file_version_t conflicting_versions[2]) {
    versioned_file_t *file = find_file(vfs, inode_num);
    if (!file) {
        /* File doesn't exist locally, just create it */
        versioned_file_t *slot = find_empty_slot(vfs);
        if (!slot) return -1;

        slot->inode_num = inode_num;
        slot->in_use = true;
        slot->version_count = 1;
        slot->versions[0] = *remote_version;
        vfs->file_count++;
        return 0;
    }

    file_version_t *current = &file->versions[file->version_count - 1];
    int relation = vfs_compare_versions(&current->vector, &remote_version->vector);

    if (relation == VR_DOMINATED || relation == VR_EQUAL) {
        /* Remote is newer or equal, accept it */
        if (relation == VR_DOMINATED && file->version_count < MAX_VERSIONS_PER_FILE) {
            file->versions[file->version_count++] = *remote_version;
        }
        return 0;
    } else if (relation == VR_DOMINATES) {
        /* Local is newer, no conflict */
        return 0;
    } else {
        /* Concurrent - conflict! */
        conflicting_versions[0] = *current;
        conflicting_versions[1] = *remote_version;
        return 1;
    }
}

int vfs_merge_versions(versioned_fs_t *vfs, uint32_t inode_num,
                       file_version_t versions[2], const uint8_t *merged_data,
                       size_t merged_len, file_version_t *merged_out) {
    versioned_file_t *file = find_file(vfs, inode_num);
    if (!file || file->version_count >= MAX_VERSIONS_PER_FILE || merged_len > MAX_DATA_SIZE) {
        return -1;
    }

    file_version_t *v = &file->versions[file->version_count];
    memset(v, 0, sizeof(file_version_t));

    /* Merge version vectors from both versions */
    v->vector = versions[0].vector;
    vv_merge(&v->vector, &versions[1].vector);

    /* Increment local counter */
    int idx = vv_get_or_add_replica(&v->vector, vfs->replica_id);
    if (idx >= 0) {
        v->vector.counters[idx]++;
    }

    v->version_id = file->versions[file->version_count - 1].version_id + 1;
    memcpy(v->data, merged_data, merged_len);
    v->data_len = merged_len;
    v->created_at = get_current_time();
    strncpy(v->created_by, vfs->replica_id, MAX_REPLICA_ID - 1);
    v->valid = true;

    file->version_count++;

    if (merged_out) {
        *merged_out = *v;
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
