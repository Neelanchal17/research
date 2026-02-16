#!/usr/bin/env python3
"""
Reference answer for: RAID Hot Spare Support
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void raid_init(RAIDArray *array, int num_data_disks, int num_hot_spares) {
    memset(array, 0, sizeof(RAIDArray));
    array->num_data_disks = num_data_disks;
    array->num_hot_spares = 0;
    array->rebuild_progress = 0;
    array->failed_disk = -1;
    array->active_spare = -1;
}

int raid_add_hot_spare(RAIDArray *array, int disk_index) {
    if (array->num_hot_spares >= MAX_HOT_SPARES) return -1;
    array->hot_spare_indices[array->num_hot_spares++] = disk_index;
    array->disks[disk_index].is_hot_spare = true;
    return 0;
}

int raid_fail_disk(RAIDArray *array, int disk_index) {
    array->disks[disk_index].failed = true;
    array->failed_disk = disk_index;

    if (array->num_hot_spares > 0) {
        int spare = array->hot_spare_indices[0];
        array->disks[spare].in_rebuild = true;
        array->disks[spare].is_hot_spare = false;
        array->active_spare = spare;
        array->num_hot_spares--;
    }
    return 0;
}

int raid_rebuild_step(RAIDArray *array) {
    if (array->active_spare < 0) return -1;
    if (array->rebuild_progress < NUM_BLOCKS) {
        array->rebuild_progress++;
    }
    return 0;
}

int raid_get_rebuild_progress(RAIDArray *array) {
    return (array->rebuild_progress * 100) / NUM_BLOCKS;
}

bool raid_is_degraded(RAIDArray *array) {
    for (int i = 0; i < array->num_data_disks; i++) {
        if (array->disks[i].failed) return true;
    }
    return false;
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
