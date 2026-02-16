#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 10: Device Driver Framework
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void dm_init(struct driver_manager *dm) {
    dm->driver_count = 0;
    for (int i = 0; i < MAX_DRIVERS; i++) {
        dm->drivers[i] = NULL;
    }
}

int dm_register_driver(struct driver_manager *dm, struct device_driver *driver) {
    if (dm->driver_count >= MAX_DRIVERS) {
        return -1;
    }
    /* Check for duplicate name */
    for (int i = 0; i < dm->driver_count; i++) {
        if (strcmp(dm->drivers[i]->name, driver->name) == 0) {
            return -1;
        }
    }
    dm->drivers[dm->driver_count++] = driver;
    return 0;
}

int dm_unregister_driver(struct driver_manager *dm, const char *name) {
    for (int i = 0; i < dm->driver_count; i++) {
        if (strcmp(dm->drivers[i]->name, name) == 0) {
            /* Shift remaining drivers */
            for (int j = i; j < dm->driver_count - 1; j++) {
                dm->drivers[j] = dm->drivers[j + 1];
            }
            dm->driver_count--;
            return 0;
        }
    }
    return -1;
}

struct device_driver *dm_find_driver(struct driver_manager *dm, const char *device_type) {
    for (int i = 0; i < dm->driver_count; i++) {
        if (strcmp(dm->drivers[i]->device_type, device_type) == 0) {
            return dm->drivers[i];
        }
    }
    return NULL;
}

int dm_get_all_drivers(struct driver_manager *dm, const char **names, int max_count) {
    int count = dm->driver_count;
    if (count > max_count) count = max_count;
    for (int i = 0; i < count; i++) {
        names[i] = dm->drivers[i]->name;
    }
    return count;
}

int dm_bind_device(struct driver_manager *dm, struct device *dev) {
    struct device_driver *driver = dm_find_driver(dm, dev->type);
    if (!driver) {
        return -1;
    }
    if (!driver->probe(dev)) {
        return -1;
    }
    if (!driver->init(dev)) {
        return -1;
    }
    dev->driver = driver;
    return 0;
}

int dm_unbind_device(struct driver_manager *dm, struct device *dev) {
    if (!dev->driver) {
        return -1;
    }
    if (!dev->driver->shutdown(dev)) {
        return -1;
    }
    dev->driver = NULL;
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
