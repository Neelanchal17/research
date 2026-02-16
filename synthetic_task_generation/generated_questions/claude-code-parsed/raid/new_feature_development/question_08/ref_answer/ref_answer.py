#!/usr/bin/env python3
"""
Reference answer for: RAID Snapshot Support
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void snap_init(SnapshotRAID *array) {
    memset(array, 0, sizeof(SnapshotRAID));
    array->snapshot_count = 0;
    array->next_snap_id = 1;
}

int snap_create(SnapshotRAID *array) {
    if (array->snapshot_count >= MAX_SNAPSHOTS) {
        return -1;
    }

    int idx = array->snapshot_count++;
    array->snapshots[idx].id = array->next_snap_id++;
    array->snapshots[idx].active = true;
    array->snapshots[idx].cow_count = 0;

    return array->snapshots[idx].id;
}

int snap_delete(SnapshotRAID *array, int snap_id) {
    for (int i = 0; i < array->snapshot_count; i++) {
        if (array->snapshots[i].id == snap_id) {
            array->snapshots[i].active = false;
            return 0;
        }
    }
    return -1;
}

static int find_snapshot(SnapshotRAID *array, int snap_id) {
    for (int i = 0; i < array->snapshot_count; i++) {
        if (array->snapshots[i].id == snap_id &&
            array->snapshots[i].active) {
            return i;
        }
    }
    return -1;
}

static bool has_cow_block(Snapshot *snap, int block) {
    for (int i = 0; i < snap->cow_count; i++) {
        if (snap->cow_blocks[i].block_id == block) {
            return true;
        }
    }
    return false;
}

static void add_cow_block(Snapshot *snap, int block, uint8_t *data) {
    if (snap->cow_count >= MAX_COW_BLOCKS) return;
    if (has_cow_block(snap, block)) return;

    int idx = snap->cow_count++;
    snap->cow_blocks[idx].block_id = block;
    memcpy(snap->cow_blocks[idx].data, data, BLOCK_SIZE);
}

int snap_write(SnapshotRAID *array, int block, uint8_t *data) {
    if (block < 0 || block >= NUM_BLOCKS) {
        return -1;
    }

    /* Perform COW for all active snapshots */
    for (int i = 0; i < array->snapshot_count; i++) {
        if (array->snapshots[i].active) {
            if (!has_cow_block(&array->snapshots[i], block)) {
                add_cow_block(&array->snapshots[i], block,
                              array->blocks[block]);
            }
        }
    }

    /* Write new data */
    memcpy(array->blocks[block], data, BLOCK_SIZE);
    return 0;
}

int snap_read(SnapshotRAID *array, int block, uint8_t *output) {
    if (block < 0 || block >= NUM_BLOCKS) {
        return -1;
    }
    memcpy(output, array->blocks[block], BLOCK_SIZE);
    return 0;
}

int snap_read_snapshot(SnapshotRAID *array, int snap_id, int block,
                       uint8_t *output) {
    int idx = find_snapshot(array, snap_id);
    if (idx < 0 || block < 0 || block >= NUM_BLOCKS) {
        return -1;
    }

    Snapshot *snap = &array->snapshots[idx];

    /* Check if block was modified after snapshot (in COW) */
    for (int i = 0; i < snap->cow_count; i++) {
        if (snap->cow_blocks[i].block_id == block) {
            memcpy(output, snap->cow_blocks[i].data, BLOCK_SIZE);
            return 0;
        }
    }

    /* Block not in COW means it hasn't changed - read from current */
    memcpy(output, array->blocks[block], BLOCK_SIZE);
    return 0;
}

int snap_cow_count(SnapshotRAID *array, int snap_id) {
    int idx = find_snapshot(array, snap_id);
    if (idx < 0) {
        return -1;
    }
    return array->snapshots[idx].cow_count;
}
'''

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
