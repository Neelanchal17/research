#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 6: Device Status Monitor
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void monitor_init(struct device_status_monitor *mon, int device_count) {
    mon->device_count = device_count;
    mon->statuses = (int *)malloc(device_count * sizeof(int));
    mon->history = (struct status_entry **)malloc(device_count * sizeof(struct status_entry *));
    mon->history_count = (int *)malloc(device_count * sizeof(int));
    mon->current_time = 0;

    for (int i = 0; i < device_count; i++) {
        mon->statuses[i] = STATUS_UNKNOWN;
        mon->history[i] = (struct status_entry *)malloc(MAX_HISTORY * sizeof(struct status_entry));
        mon->history_count[i] = 0;
    }
}

void monitor_destroy(struct device_status_monitor *mon) {
    for (int i = 0; i < mon->device_count; i++) {
        free(mon->history[i]);
    }
    free(mon->statuses);
    free(mon->history);
    free(mon->history_count);
}

bool monitor_update_status(struct device_status_monitor *mon, int device_id, int status) {
    if (device_id < 0 || device_id >= mon->device_count) {
        return false;
    }
    if (status < STATUS_ONLINE || status > STATUS_IDLE) {
        return false;
    }

    mon->statuses[device_id] = status;

    /* Add to history */
    if (mon->history_count[device_id] < MAX_HISTORY) {
        int idx = mon->history_count[device_id]++;
        mon->history[device_id][idx].timestamp = mon->current_time++;
        mon->history[device_id][idx].status = status;
    }
    return true;
}

int monitor_get_status(struct device_status_monitor *mon, int device_id) {
    if (device_id < 0 || device_id >= mon->device_count) {
        return STATUS_UNKNOWN;
    }
    return mon->statuses[device_id];
}

int monitor_get_all_by_status(struct device_status_monitor *mon, int status,
                               int *device_ids, int max_count) {
    int count = 0;
    for (int i = 0; i < mon->device_count && count < max_count; i++) {
        if (mon->statuses[i] == status) {
            device_ids[count++] = i;
        }
    }
    return count;
}

int monitor_get_status_history(struct device_status_monitor *mon, int device_id,
                                struct status_entry *entries, int max_count) {
    if (device_id < 0 || device_id >= mon->device_count) {
        return 0;
    }
    int count = mon->history_count[device_id];
    if (count > max_count) count = max_count;
    memcpy(entries, mon->history[device_id], count * sizeof(struct status_entry));
    return count;
}

bool monitor_is_healthy(struct device_status_monitor *mon, int device_id) {
    if (device_id < 0 || device_id >= mon->device_count) {
        return false;
    }
    int status = mon->statuses[device_id];
    return status == STATUS_ONLINE || status == STATUS_IDLE;
}

int monitor_get_unhealthy_devices(struct device_status_monitor *mon,
                                   int *device_ids, int max_count) {
    int count = 0;
    for (int i = 0; i < mon->device_count && count < max_count; i++) {
        if (!monitor_is_healthy(mon, i) && mon->statuses[i] != STATUS_UNKNOWN) {
            device_ids[count++] = i;
        }
    }
    return count;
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
