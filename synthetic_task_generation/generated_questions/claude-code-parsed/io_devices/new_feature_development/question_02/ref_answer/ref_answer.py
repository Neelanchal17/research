#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 1: Polling-Based Device Driver
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void driver_init(struct polling_driver *drv, struct device *dev) {
    drv->dev = dev;
    drv->poll_count = 0;
}

int driver_read_block(struct polling_driver *drv, int block_num, void *buf) {
    /* Write block number to command register */
    *(drv->dev->command_reg) = block_num;

    /* Poll status register until device is ready or error */
    uint32_t status;
    do {
        status = read_status_hook();  /* Use hook instead of direct register read */
        drv->poll_count++;
    } while (status == STATUS_BUSY);

    /* Check for error */
    if (status == STATUS_ERROR) {
        return -1;
    }

    /* Copy data from data register to buffer */
    memcpy(buf, (void*)drv->dev->data_reg, BLOCK_SIZE);

    return 0;
}

int driver_get_poll_count(struct polling_driver *drv) {
    return drv->poll_count;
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
