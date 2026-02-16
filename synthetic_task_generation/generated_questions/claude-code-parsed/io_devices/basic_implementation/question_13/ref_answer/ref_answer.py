#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 13: Device Status Polling
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
int poll_device_ready(Device* dev, int max_iterations) {
    for (int i = 1; i <= max_iterations; i++) {
        /* Simulate the poll to update status */
        simulate_poll(dev);

        /* Check if READY=1 and BUSY=0 */
        uint8_t status = dev->status;
        if ((status & STATUS_READY) && !(status & STATUS_BUSY)) {
            return i;
        }
    }
    return -1;  /* Timeout */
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
