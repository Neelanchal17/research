#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 21: Device Driver State Machine
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
static const char *state_names[] = {
    "UNINITIALIZED",
    "INITIALIZED",
    "READY",
    "BUSY",
    "ERROR"
};

void driver_init(struct device_driver *drv) {
    drv->state = STATE_UNINITIALIZED;
}

bool driver_initialize(struct device_driver *drv) {
    if (drv->state != STATE_UNINITIALIZED) {
        return false;
    }
    drv->state = STATE_INITIALIZED;
    return true;
}

bool driver_start(struct device_driver *drv) {
    if (drv->state != STATE_INITIALIZED) {
        return false;
    }
    drv->state = STATE_READY;
    return true;
}

bool driver_submit_request(struct device_driver *drv) {
    if (drv->state != STATE_READY) {
        return false;
    }
    drv->state = STATE_BUSY;
    return true;
}

bool driver_complete_request(struct device_driver *drv) {
    if (drv->state != STATE_BUSY) {
        return false;
    }
    drv->state = STATE_READY;
    return true;
}

bool driver_report_error(struct device_driver *drv) {
    if (drv->state == STATE_ERROR) {
        return false;
    }
    drv->state = STATE_ERROR;
    return true;
}

bool driver_reset(struct device_driver *drv) {
    if (drv->state != STATE_ERROR) {
        return false;
    }
    drv->state = STATE_UNINITIALIZED;
    return true;
}

int driver_get_state(struct device_driver *drv) {
    return drv->state;
}

const char *driver_get_state_name(struct device_driver *drv) {
    if (drv->state < 0 || drv->state > 4) {
        return "UNKNOWN";
    }
    return state_names[drv->state];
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
