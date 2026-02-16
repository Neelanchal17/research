#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 7: Simple File Versioning

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
/* Find versioned file by inode */
static versioned_file_t* find_versioned_file(version_system_t *vs, int inode) {
    for (int i = 0; i < vs->file_count; i++) {
        if (vs->files[i].in_use && vs->files[i].inode == inode) {
            return &vs->files[i];
        }
    }
    return NULL;
}

/* Find version by number in a file */
static file_version_t* find_version(versioned_file_t *file, int version_num) {
    for (int i = 0; i < file->version_count; i++) {
        if (file->versions[i].version_num == version_num) {
            return &file->versions[i];
        }
    }
    return NULL;
}

/* Initialize versioning system */
void version_init(version_system_t *vs, int max_versions) {
    memset(vs, 0, sizeof(version_system_t));
    vs->max_versions = max_versions;
    vs->file_count = 0;
}

/* Create new version of file. Returns version number or -1 on error */
int version_create(version_system_t *vs, int inode, const void *data, size_t size) {
    if (size > MAX_DATA_SIZE) {
        return -1;
    }

    versioned_file_t *file = find_versioned_file(vs, inode);

    if (!file) {
        if (vs->file_count >= MAX_FILES) {
            return -1;
        }
        file = &vs->files[vs->file_count++];
        file->inode = inode;
        file->version_count = 0;
        file->current_version = 0;
        file->in_use = true;
    }

    if (file->version_count >= MAX_VERSIONS) {
        return -1;
    }

    int new_version_num = file->current_version + 1;

    file_version_t *version = &file->versions[file->version_count++];
    version->version_num = new_version_num;
    version->timestamp = time(NULL);
    version->size = size;
    memcpy(version->data, data, size);

    file->current_version = new_version_num;

    return new_version_num;
}

/* Get specific version. Returns data size or -1 if not found */
ssize_t version_get(version_system_t *vs, int inode, int version_num,
                    void *data, size_t max_size) {
    versioned_file_t *file = find_versioned_file(vs, inode);
    if (!file) {
        return -1;
    }

    file_version_t *version = find_version(file, version_num);
    if (!version) {
        return -1;
    }

    size_t copy_size = version->size;
    if (copy_size > max_size) {
        copy_size = max_size;
    }

    memcpy(data, version->data, copy_size);
    return version->size;
}

/* Revert to specific version. Returns 0 on success */
int version_revert(version_system_t *vs, int inode, int version_num) {
    versioned_file_t *file = find_versioned_file(vs, inode);
    if (!file) {
        return -1;
    }

    file_version_t *version = find_version(file, version_num);
    if (!version) {
        return -1;
    }

    /* Create a new version with the old content */
    if (file->version_count >= MAX_VERSIONS) {
        return -1;
    }

    int new_version_num = file->current_version + 1;
    file_version_t *new_version = &file->versions[file->version_count++];
    new_version->version_num = new_version_num;
    new_version->timestamp = time(NULL);
    new_version->size = version->size;
    memcpy(new_version->data, version->data, version->size);

    file->current_version = new_version_num;

    return 0;
}

/* Delete old versions before given version. Returns count deleted */
int version_prune(version_system_t *vs, int inode, int keep_version) {
    versioned_file_t *file = find_versioned_file(vs, inode);
    if (!file) {
        return 0;
    }

    int deleted = 0;
    int new_count = 0;

    for (int i = 0; i < file->version_count; i++) {
        if (file->versions[i].version_num >= keep_version) {
            /* Keep this version */
            if (new_count != i) {
                file->versions[new_count] = file->versions[i];
            }
            new_count++;
        } else {
            deleted++;
        }
    }

    file->version_count = new_count;
    return deleted;
}

/* Get current version number */
int version_current(version_system_t *vs, int inode) {
    versioned_file_t *file = find_versioned_file(vs, inode);
    if (!file) {
        return -1;
    }
    return file->current_version;
}

/* Get version count for file */
int version_count(version_system_t *vs, int inode) {
    versioned_file_t *file = find_versioned_file(vs, inode);
    if (!file) {
        return 0;
    }
    return file->version_count;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
