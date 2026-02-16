#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 1: Add Timeout Support to Device Driver
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void driver_init(struct timeout_driver *drv, struct device *dev,
                 uint32_t default_timeout_us) {
    drv->dev = dev;
    drv->default_timeout_us = default_timeout_us;
    drv->timeout_count = 0;
    drv->total_ops = 0;
}

int driver_read_with_timeout(struct timeout_driver *drv, uint32_t *data,
                             uint32_t timeout_us) {
    uint32_t timeout = (timeout_us == 0) ? drv->default_timeout_us : timeout_us;
    uint32_t elapsed = 0;

    drv->total_ops++;

    while (elapsed < timeout) {
        uint32_t status = get_device_status(drv->dev);
        if (status == DEV_STATUS_READY) {
            *data = *(drv->dev->data_reg);
            return STATUS_OK;
        }
        if (status == DEV_STATUS_ERROR) {
            return STATUS_ERROR;
        }
        busy_wait_us(1);
        elapsed++;
    }

    drv->timeout_count++;
    return STATUS_TIMEOUT;
}

int driver_write_with_timeout(struct timeout_driver *drv, uint32_t data,
                              uint32_t timeout_us) {
    uint32_t timeout = (timeout_us == 0) ? drv->default_timeout_us : timeout_us;
    uint32_t elapsed = 0;

    drv->total_ops++;

    while (elapsed < timeout) {
        uint32_t status = get_device_status(drv->dev);
        if (status == DEV_STATUS_READY) {
            *(drv->dev->data_reg) = data;
            return STATUS_OK;
        }
        if (status == DEV_STATUS_ERROR) {
            return STATUS_ERROR;
        }
        busy_wait_us(1);
        elapsed++;
    }

    drv->timeout_count++;
    return STATUS_TIMEOUT;
}

void driver_set_default_timeout(struct timeout_driver *drv, uint32_t timeout_us) {
    drv->default_timeout_us = timeout_us;
}

uint32_t driver_get_timeout_count(struct timeout_driver *drv) {
    return drv->timeout_count;
}

uint32_t driver_get_total_ops(struct timeout_driver *drv) {
    return drv->total_ops;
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
