#!/usr/bin/env python3
"""
Reference answer for: RAID Hot Spare Management
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
/* Global rebuild progress tracking (in a real implementation, this would be in the struct) */
static int g_rebuild_progress = 0;

void raid_spares_init(RAIDWithSpares *array, int num_data_disks,
                      int spare_disk_ids[], int num_spares) {
    memset(array, 0, sizeof(RAIDWithSpares));
    array->num_data_disks = num_data_disks;
    array->active_spare = -1;
    g_rebuild_progress = 0;  /* Reset rebuild progress on init */

    for (int i = 0; i < num_data_disks; i++) {
        array->disk_states[i] = DISK_HEALTHY;
    }

    array->num_spares = num_spares;
    for (int i = 0; i < num_spares && i < MAX_SPARES; i++) {
        array->spare_disks[i] = spare_disk_ids[i];
        array->disk_states[spare_disk_ids[i]] = DISK_SPARE_STANDBY;
    }
}

int raid_report_failure(RAIDWithSpares *array, int disk_id) {
    if (disk_id < 0 || disk_id >= array->num_data_disks) {
        return -1;
    }

    array->disk_states[disk_id] = DISK_FAILED;
    g_rebuild_progress = 0;  /* Reset rebuild progress when new failure occurs */

    /* Find an available spare */
    for (int i = 0; i < array->num_spares; i++) {
        int spare = array->spare_disks[i];
        if (array->disk_states[spare] == DISK_SPARE_STANDBY) {
            array->disk_states[spare] = DISK_REBUILDING;
            array->active_spare = spare;
            return 0;
        }
    }

    array->active_spare = -1;  /* No spare available */
    return -1;
}

void raid_rebuild_step(RAIDWithSpares *array) {
    if (array->active_spare < 0) return;

    for (int i = 0; i < MAX_DISKS; i++) {
        if (array->disk_states[i] == DISK_REBUILDING) {
            /* Increment rebuild progress (one step = 1%) */
            if (g_rebuild_progress < 100) {
                g_rebuild_progress++;
            }
            return;
        }
    }
}

void raid_complete_rebuild(RAIDWithSpares *array) {
    if (array->active_spare < 0) return;

    for (int i = 0; i < MAX_DISKS; i++) {
        if (array->disk_states[i] == DISK_REBUILDING) {
            array->disk_states[i] = DISK_SPARE_ACTIVE;
            g_rebuild_progress = 100;
            return;
        }
    }
}

ArrayHealth raid_get_health(RAIDWithSpares *array) {
    ArrayHealth health = {true, false, false, -1, -1, 0};

    for (int i = 0; i < array->num_data_disks; i++) {
        if (array->disk_states[i] == DISK_FAILED) {
            health.failed_disk = i;
            health.degraded = true;
            health.array_healthy = false;
        }
    }

    if (array->active_spare >= 0) {
        health.spare_in_use = array->active_spare;
        if (array->disk_states[array->active_spare] == DISK_REBUILDING) {
            health.rebuilding = true;
            health.degraded = true;
            health.rebuild_percent = g_rebuild_progress;
        } else if (array->disk_states[array->active_spare] == DISK_SPARE_ACTIVE) {
            health.array_healthy = true;
            health.degraded = false;
            health.rebuild_percent = 100;
        }
    } else if (health.degraded) {
        health.spare_in_use = -1;
    }

    return health;
}

DiskStatus raid_get_disk_status(RAIDWithSpares *array, int disk_id) {
    DiskStatus status = {disk_id, DISK_HEALTHY, 0};
    if (disk_id >= 0 && disk_id < MAX_DISKS) {
        status.state = array->disk_states[disk_id];
        if (status.state == DISK_REBUILDING) {
            status.rebuild_progress = g_rebuild_progress;
        }
    }
    return status;
}

int raid_add_spare(RAIDWithSpares *array, int disk_id) {
    if (array->num_spares >= MAX_SPARES) return -1;

    array->spare_disks[array->num_spares++] = disk_id;

    /* Check if we need to activate it immediately */
    for (int i = 0; i < array->num_data_disks; i++) {
        if (array->disk_states[i] == DISK_FAILED && array->active_spare < 0) {
            array->disk_states[disk_id] = DISK_REBUILDING;
            array->active_spare = disk_id;
            g_rebuild_progress = 0;
            return 0;
        }
    }

    array->disk_states[disk_id] = DISK_SPARE_STANDBY;
    return 0;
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
