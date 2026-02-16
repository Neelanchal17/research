#!/usr/bin/env python3
"""
Reference answer for: Copy-on-Write Snapshot System
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void sfs_init(SnapshotFS *fs) {
    memset(fs, 0, sizeof(SnapshotFS));
    for (int i = 0; i < MAX_BLOCKS; i++) fs->current[i].physical_block = -1;
}

bool sfs_write_block(SnapshotFS *fs, int block_id, const uint8_t *data) {
    if (block_id < 0 || block_id >= MAX_BLOCKS) return false;
    int pb = fs->physical_count++;
    memcpy(fs->physical[pb].data, data, BLOCK_SIZE);
    fs->physical[pb].ref_count = 1;
    if (fs->current[block_id].physical_block >= 0)
        fs->physical[fs->current[block_id].physical_block].ref_count--;
    fs->current[block_id].physical_block = pb;
    return true;
}

bool sfs_read_block(SnapshotFS *fs, int block_id, uint8_t *out) {
    if (block_id < 0 || block_id >= MAX_BLOCKS) return false;
    int pb = fs->current[block_id].physical_block;
    if (pb < 0) { memset(out, 0, BLOCK_SIZE); return true; }
    memcpy(out, fs->physical[pb].data, BLOCK_SIZE);
    return true;
}

int sfs_create_snapshot(SnapshotFS *fs, const char *name) {
    if (fs->snapshot_count >= MAX_SNAPSHOTS) return -1;
    Snapshot *s = &fs->snapshots[fs->snapshot_count];
    s->id = fs->next_snapshot_id++;
    strncpy(s->name, name, 63);
    s->timestamp = time(NULL);
    memcpy(s->mappings, fs->current, sizeof(fs->current));
    s->valid = true;
    for (int i = 0; i < MAX_BLOCKS; i++)
        if (s->mappings[i].physical_block >= 0)
            fs->physical[s->mappings[i].physical_block].ref_count++;
    return fs->snapshot_count++;
}

bool sfs_read_from_snapshot(SnapshotFS *fs, int snap_id, int block_id, uint8_t *out) {
    if (snap_id < 0 || snap_id >= fs->snapshot_count || !fs->snapshots[snap_id].valid) return false;
    int pb = fs->snapshots[snap_id].mappings[block_id].physical_block;
    if (pb < 0) { memset(out, 0, BLOCK_SIZE); return true; }
    memcpy(out, fs->physical[pb].data, BLOCK_SIZE);
    return true;
}

int sfs_delete_snapshot(SnapshotFS *fs, int snap_id) {
    if (snap_id < 0 || snap_id >= fs->snapshot_count) return -1;
    fs->snapshots[snap_id].valid = false;
    return 0;
}

int sfs_list_snapshots(SnapshotFS *fs, int *out_ids, int max) {
    int count = 0;
    for (int i = 0; i < fs->snapshot_count && count < max; i++)
        if (fs->snapshots[i].valid) out_ids[count++] = i;
    return count;
}

void sfs_get_space_usage(SnapshotFS *fs, int *total, int *unique, int *shared) {
    *total = fs->physical_count;
    *unique = *shared = 0;
    for (int i = 0; i < fs->physical_count; i++) {
        if (fs->physical[i].ref_count == 1) (*unique)++;
        else if (fs->physical[i].ref_count > 1) (*shared)++;
    }
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
