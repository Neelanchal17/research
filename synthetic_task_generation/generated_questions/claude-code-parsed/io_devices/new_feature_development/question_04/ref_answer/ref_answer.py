#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 4: Add Power Management Support
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
static int find_device(struct power_manager *pm, const char *device_id) {
    for (int i = 0; i < pm->device_count; i++) {
        if (pm->devices[i].registered &&
            strcmp(pm->devices[i].id, device_id) == 0) {
            return i;
        }
    }
    return -1;
}

void power_init(struct power_manager *pm) {
    pm->device_count = 0;
    pm->current_time_ms = 0;
    for (int i = 0; i < MAX_DEVICES; i++) {
        pm->devices[i].registered = false;
    }
}

bool power_register_device(struct power_manager *pm, const char *device_id,
                           struct power_caps *caps) {
    if (pm->device_count >= MAX_DEVICES) return false;

    int idx = pm->device_count++;
    strncpy(pm->devices[idx].id, device_id, MAX_ID_LEN - 1);
    pm->devices[idx].id[MAX_ID_LEN - 1] = '\\0';
    pm->devices[idx].current_state = POWER_ACTIVE;
    pm->devices[idx].caps = *caps;
    pm->devices[idx].last_activity_ms = pm->current_time_ms;
    pm->devices[idx].state_enter_time_ms = pm->current_time_ms;
    for (int i = 0; i < 5; i++) {
        pm->devices[idx].time_in_state[i] = 0;
    }
    pm->devices[idx].registered = true;

    return true;
}

bool power_set_state(struct power_manager *pm, const char *device_id, int state) {
    int idx = find_device(pm, device_id);
    if (idx < 0) return false;

    /* Cannot transition from OFF to anything except ACTIVE */
    if (pm->devices[idx].current_state == POWER_OFF && state != POWER_ACTIVE) {
        return false;
    }

    /* Update time in previous state */
    pm->devices[idx].time_in_state[pm->devices[idx].current_state] +=
        pm->current_time_ms - pm->devices[idx].state_enter_time_ms;

    pm->devices[idx].current_state = state;
    pm->devices[idx].state_enter_time_ms = pm->current_time_ms;

    return true;
}

int power_get_state(struct power_manager *pm, const char *device_id) {
    int idx = find_device(pm, device_id);
    if (idx < 0) return -1;
    return pm->devices[idx].current_state;
}

void power_on_io_activity(struct power_manager *pm, const char *device_id) {
    int idx = find_device(pm, device_id);
    if (idx < 0) return;

    pm->devices[idx].last_activity_ms = pm->current_time_ms;

    /* Wake device if sleeping */
    if (pm->devices[idx].current_state != POWER_ACTIVE &&
        pm->devices[idx].current_state != POWER_OFF) {
        power_set_state(pm, device_id, POWER_ACTIVE);
    }
}

int power_check_idle_devices(struct power_manager *pm, uint64_t current_time_ms,
                             struct power_transition *transitions, int max_transitions) {
    pm->current_time_ms = current_time_ms;
    int count = 0;

    for (int i = 0; i < pm->device_count && count < max_transitions; i++) {
        if (!pm->devices[i].registered) continue;
        if (pm->devices[i].current_state != POWER_ACTIVE) continue;

        uint64_t idle_time = current_time_ms - pm->devices[i].last_activity_ms;
        if (idle_time >= pm->devices[i].caps.idle_timeout_ms) {
            strncpy(transitions[count].device_id, pm->devices[i].id, MAX_ID_LEN - 1);
            transitions[count].device_id[MAX_ID_LEN - 1] = '\\0';
            transitions[count].new_state = POWER_IDLE;
            count++;
        }
    }

    return count;
}

void power_get_stats(struct power_manager *pm, const char *device_id,
                     uint64_t times[5]) {
    int idx = find_device(pm, device_id);
    if (idx < 0) {
        for (int i = 0; i < 5; i++) times[i] = 0;
        return;
    }

    for (int i = 0; i < 5; i++) {
        times[i] = pm->devices[idx].time_in_state[i];
    }
    /* Add time in current state */
    times[pm->devices[idx].current_state] +=
        pm->current_time_ms - pm->devices[idx].state_enter_time_ms;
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
