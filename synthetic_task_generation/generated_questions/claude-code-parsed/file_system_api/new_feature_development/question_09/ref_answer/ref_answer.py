#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 9: Atomic Rename with Backup

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
/* Find file by path, returns index or -1 */
static int find_file(atomic_fs_t *fs, const char *path) {
    for (int i = 0; i < fs->file_count; i++) {
        if (fs->files[i].exists && strcmp(fs->files[i].path, path) == 0) {
            return i;
        }
    }
    return -1;
}

/* Initialize atomic FS */
void atomic_init(atomic_fs_t *fs, const char *backup_suffix) {
    memset(fs, 0, sizeof(atomic_fs_t));
    strncpy(fs->backup_suffix, backup_suffix, sizeof(fs->backup_suffix) - 1);
}

/* Create or update file */
int atomic_write(atomic_fs_t *fs, const char *path, const void *data, size_t size) {
    if (size > 4096) return -1;

    int idx = find_file(fs, path);
    if (idx < 0) {
        if (fs->file_count >= MAX_FILES) return -1;
        idx = fs->file_count++;
        strncpy(fs->files[idx].path, path, MAX_PATH - 1);
        fs->files[idx].exists = true;
        fs->files[idx].has_backup = false;
    }

    memcpy(fs->files[idx].data, data, size);
    fs->files[idx].size = size;
    return 0;
}

/* Rename file atomically. Creates backup of target if exists. */
int atomic_rename(atomic_fs_t *fs, const char *oldpath, const char *newpath) {
    int src_idx = find_file(fs, oldpath);
    if (src_idx < 0) return -1;

    int dst_idx = find_file(fs, newpath);

    if (dst_idx >= 0) {
        /* Target exists - create backup */
        memcpy(fs->files[dst_idx].backup_path, fs->files[dst_idx].path, MAX_PATH);
        fs->files[dst_idx].has_backup = true;
        /* Store backup data in a temporary manner - use same entry */
        /* We need to save old data before overwriting */
        uint8_t backup_data[4096];
        size_t backup_size = fs->files[dst_idx].size;
        memcpy(backup_data, fs->files[dst_idx].data, backup_size);

        /* Copy source data to target */
        memcpy(fs->files[dst_idx].data, fs->files[src_idx].data, fs->files[src_idx].size);
        fs->files[dst_idx].size = fs->files[src_idx].size;

        /* Store backup - we'll use a hack: store in backup_path area is not enough,
           so we create a new entry for backup */
        if (fs->file_count < MAX_FILES) {
            int bak_idx = fs->file_count++;
            snprintf(fs->files[bak_idx].path, MAX_PATH, "%s%s", newpath, fs->backup_suffix);
            memcpy(fs->files[bak_idx].data, backup_data, backup_size);
            fs->files[bak_idx].size = backup_size;
            fs->files[bak_idx].exists = true;
            fs->files[bak_idx].has_backup = false;
            strncpy(fs->files[dst_idx].backup_path, fs->files[bak_idx].path, MAX_PATH);
        }

        /* Remove source */
        fs->files[src_idx].exists = false;
    } else {
        /* Target doesn't exist - just rename source */
        strncpy(fs->files[src_idx].path, newpath, MAX_PATH - 1);
        fs->files[src_idx].has_backup = false;
    }

    return 0;
}

/* Restore file from backup */
int atomic_restore(atomic_fs_t *fs, const char *path) {
    int idx = find_file(fs, path);
    if (idx < 0 || !fs->files[idx].has_backup) return -1;

    /* Find backup file */
    int bak_idx = find_file(fs, fs->files[idx].backup_path);
    if (bak_idx < 0) return -1;

    /* Restore data from backup */
    memcpy(fs->files[idx].data, fs->files[bak_idx].data, fs->files[bak_idx].size);
    fs->files[idx].size = fs->files[bak_idx].size;

    /* Remove backup */
    fs->files[bak_idx].exists = false;
    fs->files[idx].has_backup = false;

    return 0;
}

/* Check if backup exists for path */
bool atomic_has_backup(atomic_fs_t *fs, const char *path) {
    int idx = find_file(fs, path);
    if (idx < 0) return false;
    return fs->files[idx].has_backup;
}

/* Delete backup for path */
int atomic_delete_backup(atomic_fs_t *fs, const char *path) {
    int idx = find_file(fs, path);
    if (idx < 0 || !fs->files[idx].has_backup) return -1;

    /* Find and remove backup file */
    int bak_idx = find_file(fs, fs->files[idx].backup_path);
    if (bak_idx >= 0) {
        fs->files[bak_idx].exists = false;
    }

    fs->files[idx].has_backup = false;
    return 0;
}

/* Read file data */
ssize_t atomic_read(atomic_fs_t *fs, const char *path, void *data, size_t size) {
    int idx = find_file(fs, path);
    if (idx < 0) return -1;

    size_t to_read = fs->files[idx].size < size ? fs->files[idx].size : size;
    memcpy(data, fs->files[idx].data, to_read);
    return (ssize_t)to_read;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
