#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 3: Add Hot-Plug Device Support
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void hotplug_init(struct hotplug_manager *mgr) {
    mgr->device_count = 0;
    mgr->added_callback_count = 0;
    mgr->removed_callback_count = 0;
    for (int i = 0; i < MAX_DEVICES; i++) {
        mgr->devices[i].ready = false;
    }
}

bool hotplug_on_device_added(struct hotplug_manager *mgr,
                             const char *device_id, int device_type) {
    if (device_type == DEV_TYPE_UNKNOWN) {
        return false;
    }
    if (mgr->device_count >= MAX_DEVICES) {
        return false;
    }

    int idx = mgr->device_count++;
    strncpy(mgr->devices[idx].id, device_id, MAX_ID_LEN - 1);
    mgr->devices[idx].id[MAX_ID_LEN - 1] = '\\0';
    mgr->devices[idx].type = device_type;
    mgr->devices[idx].ready = true;

    /* Notify callbacks */
    for (int i = 0; i < mgr->added_callback_count; i++) {
        if (mgr->added_callbacks[i]) {
            mgr->added_callbacks[i](device_id, EVENT_ADDED);
        }
    }

    return true;
}

bool hotplug_on_device_removed(struct hotplug_manager *mgr,
                               const char *device_id) {
    for (int i = 0; i < mgr->device_count; i++) {
        if (strcmp(mgr->devices[i].id, device_id) == 0) {
            /* Notify callbacks */
            for (int j = 0; j < mgr->removed_callback_count; j++) {
                if (mgr->removed_callbacks[j]) {
                    mgr->removed_callbacks[j](device_id, EVENT_REMOVED);
                }
            }

            /* Remove by shifting remaining devices */
            for (int j = i; j < mgr->device_count - 1; j++) {
                mgr->devices[j] = mgr->devices[j + 1];
            }
            mgr->device_count--;
            return true;
        }
    }
    return false;
}

int hotplug_get_active_devices(struct hotplug_manager *mgr,
                               char ids[][MAX_ID_LEN], int max_ids) {
    int count = 0;
    for (int i = 0; i < mgr->device_count && count < max_ids; i++) {
        strncpy(ids[count], mgr->devices[i].id, MAX_ID_LEN - 1);
        ids[count][MAX_ID_LEN - 1] = '\\0';
        count++;
    }
    return count;
}

bool hotplug_is_device_ready(struct hotplug_manager *mgr,
                             const char *device_id) {
    for (int i = 0; i < mgr->device_count; i++) {
        if (strcmp(mgr->devices[i].id, device_id) == 0) {
            return mgr->devices[i].ready;
        }
    }
    return false;
}

bool hotplug_register_callback(struct hotplug_manager *mgr,
                               int event, hotplug_callback_t callback) {
    if (event == EVENT_ADDED) {
        if (mgr->added_callback_count >= MAX_CALLBACKS) return false;
        mgr->added_callbacks[mgr->added_callback_count++] = callback;
        return true;
    } else if (event == EVENT_REMOVED) {
        if (mgr->removed_callback_count >= MAX_CALLBACKS) return false;
        mgr->removed_callbacks[mgr->removed_callback_count++] = callback;
        return true;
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
