#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 10: File System Snapshots

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
/* Find file by inode in file array, returns index or -1 */
static int find_file_by_inode(file_state_t *files, int count, int inode) {
    for (int i = 0; i < count; i++) {
        if (files[i].exists && files[i].inode == inode) {
            return i;
        }
    }
    return -1;
}

/* Find snapshot by ID */
static int find_snapshot(snapshot_fs_t *sfs, int snap_id) {
    for (int i = 0; i < MAX_SNAPSHOTS; i++) {
        if (sfs->snapshots[i].in_use && sfs->snapshots[i].id == snap_id) {
            return i;
        }
    }
    return -1;
}

/* Initialize snapshot FS */
void snapshot_init(snapshot_fs_t *sfs) {
    memset(sfs, 0, sizeof(snapshot_fs_t));
}

/* Write file in current state */
int snapshot_write(snapshot_fs_t *sfs, int inode, const void *data, size_t size) {
    if (size > MAX_DATA_SIZE) return -1;

    int idx = find_file_by_inode(sfs->current, sfs->current_count, inode);
    if (idx < 0) {
        if (sfs->current_count >= MAX_FILES) return -1;
        idx = sfs->current_count++;
        sfs->current[idx].inode = inode;
        sfs->current[idx].exists = true;
    }

    memcpy(sfs->current[idx].data, data, size);
    sfs->current[idx].size = size;
    return 0;
}

/* Delete file in current state */
int snapshot_delete(snapshot_fs_t *sfs, int inode) {
    int idx = find_file_by_inode(sfs->current, sfs->current_count, inode);
    if (idx < 0) return -1;
    sfs->current[idx].exists = false;
    return 0;
}

/* Create snapshot. Returns snapshot ID or -1 on error */
int snapshot_create(snapshot_fs_t *sfs, const char *name) {
    /* Find free slot */
    int slot = -1;
    for (int i = 0; i < MAX_SNAPSHOTS; i++) {
        if (!sfs->snapshots[i].in_use) {
            slot = i;
            break;
        }
    }
    if (slot < 0) return -1;

    snapshot_t *snap = &sfs->snapshots[slot];
    snap->id = slot;
    strncpy(snap->name, name, sizeof(snap->name) - 1);
    snap->timestamp = time(NULL);
    snap->in_use = true;

    /* Copy current state */
    snap->file_count = 0;
    for (int i = 0; i < sfs->current_count; i++) {
        if (sfs->current[i].exists) {
            memcpy(&snap->files[snap->file_count], &sfs->current[i], sizeof(file_state_t));
            snap->file_count++;
        }
    }

    sfs->snapshot_count++;
    return snap->id;
}

/* Delete snapshot */
int snapshot_remove(snapshot_fs_t *sfs, int snap_id) {
    int idx = find_snapshot(sfs, snap_id);
    if (idx < 0) return -1;

    sfs->snapshots[idx].in_use = false;
    sfs->snapshot_count--;
    return 0;
}

/* Read file from snapshot (snap_id -1 means current) */
ssize_t snapshot_read(snapshot_fs_t *sfs, int snap_id, int inode,
                      void *data, size_t size) {
    file_state_t *files;
    int count;

    if (snap_id < 0) {
        files = sfs->current;
        count = sfs->current_count;
    } else {
        int idx = find_snapshot(sfs, snap_id);
        if (idx < 0) return -1;
        files = sfs->snapshots[idx].files;
        count = sfs->snapshots[idx].file_count;
    }

    int fidx = find_file_by_inode(files, count, inode);
    if (fidx < 0) return -1;

    size_t to_read = files[fidx].size < size ? files[fidx].size : size;
    memcpy(data, files[fidx].data, to_read);
    return (ssize_t)to_read;
}

/* Rollback to snapshot (restore all files) */
int snapshot_rollback(snapshot_fs_t *sfs, int snap_id) {
    int idx = find_snapshot(sfs, snap_id);
    if (idx < 0) return -1;

    snapshot_t *snap = &sfs->snapshots[idx];

    /* Clear current and copy from snapshot */
    sfs->current_count = 0;
    for (int i = 0; i < snap->file_count; i++) {
        memcpy(&sfs->current[i], &snap->files[i], sizeof(file_state_t));
        sfs->current_count++;
    }

    return 0;
}

/* Get snapshot count */
int snapshot_count(snapshot_fs_t *sfs) {
    return sfs->snapshot_count;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
