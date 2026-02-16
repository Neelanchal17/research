#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 11: Add Device Capability Discovery
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
static struct device_caps* find_or_create_device(struct capability_manager *cm,
                                                  const char *device_id) {
    /* Find existing */
    for (int i = 0; i < cm->device_count; i++) {
        if (cm->devices[i].active && strcmp(cm->devices[i].device_id, device_id) == 0) {
            return &cm->devices[i];
        }
    }
    /* Create new */
    if (cm->device_count >= MAX_DEVICES) return NULL;
    int idx = cm->device_count++;
    strncpy(cm->devices[idx].device_id, device_id, MAX_ID_LEN - 1);
    cm->devices[idx].device_id[MAX_ID_LEN - 1] = '\\0';
    cm->devices[idx].cap_count = 0;
    cm->devices[idx].active = true;
    return &cm->devices[idx];
}

void capmgr_init(struct capability_manager *cm) {
    cm->device_count = 0;
    for (int i = 0; i < MAX_DEVICES; i++) {
        cm->devices[i].active = false;
    }
}

void capmgr_register_capability(struct capability_manager *cm,
                                const char *device_id,
                                const char *capability,
                                struct cap_param *params, int param_count) {
    struct device_caps *dev = find_or_create_device(cm, device_id);
    if (!dev || dev->cap_count >= MAX_CAPABILITIES) return;

    int idx = dev->cap_count++;
    strncpy(dev->capabilities[idx].name, capability, MAX_CAP_LEN - 1);
    dev->capabilities[idx].name[MAX_CAP_LEN - 1] = '\\0';
    dev->capabilities[idx].param_count = 0;
    dev->capabilities[idx].active = true;

    for (int i = 0; i < param_count && i < MAX_PARAMS; i++) {
        dev->capabilities[idx].params[i] = params[i];
        dev->capabilities[idx].param_count++;
    }
}

bool capmgr_has_capability(struct capability_manager *cm,
                           const char *device_id,
                           const char *capability) {
    struct device_caps *dev = find_or_create_device(cm, device_id);
    if (!dev) return false;

    for (int i = 0; i < dev->cap_count; i++) {
        if (dev->capabilities[i].active &&
            strcmp(dev->capabilities[i].name, capability) == 0) {
            return true;
        }
    }
    return false;
}

int capmgr_get_capability_params(struct capability_manager *cm,
                                 const char *device_id,
                                 const char *capability,
                                 struct cap_param *out_params, int max_params) {
    struct device_caps *dev = find_or_create_device(cm, device_id);
    if (!dev) return -1;

    for (int i = 0; i < dev->cap_count; i++) {
        if (dev->capabilities[i].active &&
            strcmp(dev->capabilities[i].name, capability) == 0) {
            int count = dev->capabilities[i].param_count;
            if (count > max_params) count = max_params;
            for (int j = 0; j < count; j++) {
                out_params[j] = dev->capabilities[i].params[j];
            }
            return count;
        }
    }
    return -1;
}

int capmgr_list_capabilities(struct capability_manager *cm,
                             const char *device_id,
                             char out_caps[][MAX_CAP_LEN], int max_caps) {
    struct device_caps *dev = find_or_create_device(cm, device_id);
    if (!dev) return 0;

    int count = 0;
    for (int i = 0; i < dev->cap_count && count < max_caps; i++) {
        if (dev->capabilities[i].active) {
            strncpy(out_caps[count], dev->capabilities[i].name, MAX_CAP_LEN - 1);
            out_caps[count][MAX_CAP_LEN - 1] = '\\0';
            count++;
        }
    }
    return count;
}

int capmgr_find_devices_with_capability(struct capability_manager *cm,
                                        const char *capability,
                                        char out_devices[][MAX_ID_LEN],
                                        int max_devices) {
    int count = 0;
    for (int i = 0; i < cm->device_count && count < max_devices; i++) {
        if (!cm->devices[i].active) continue;

        for (int j = 0; j < cm->devices[i].cap_count; j++) {
            if (cm->devices[i].capabilities[j].active &&
                strcmp(cm->devices[i].capabilities[j].name, capability) == 0) {
                strncpy(out_devices[count], cm->devices[i].device_id, MAX_ID_LEN - 1);
                out_devices[count][MAX_ID_LEN - 1] = '\\0';
                count++;
                break;
            }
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
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
