#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 17: Memory-Mapped Device Register Interface
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
static void record_access(struct mmio_device *dev, const char *type, int offset, uint32_t value) {
    if (dev->access_count < MAX_ACCESSES) {
        strncpy(dev->accesses[dev->access_count].type, type, 7);
        dev->accesses[dev->access_count].type[7] = '\\0';
        dev->accesses[dev->access_count].offset = offset;
        dev->accesses[dev->access_count].value = value;
        dev->access_count++;
    }
}

void mmio_init(struct mmio_device *dev, uint32_t base_addr) {
    dev->base_addr = base_addr;
    dev->status_reg = 0x00;
    dev->command_reg = 0x00;
    dev->data_reg = 0x00000000;
    dev->access_count = 0;
}

uint8_t mmio_read_status(struct mmio_device *dev) {
    uint8_t value = dev->status_reg;
    record_access(dev, "read", REG_OFFSET_STATUS, value);
    return value;
}

void mmio_write_command(struct mmio_device *dev, uint8_t cmd) {
    dev->command_reg = cmd;
    record_access(dev, "write", REG_OFFSET_COMMAND, cmd);
}

void mmio_write_data(struct mmio_device *dev, uint32_t data) {
    dev->data_reg = data;
    record_access(dev, "write", REG_OFFSET_DATA, data);
}

uint32_t mmio_read_data(struct mmio_device *dev) {
    uint32_t value = dev->data_reg;
    record_access(dev, "read", REG_OFFSET_DATA, value);
    return value;
}

int mmio_get_access_count(struct mmio_device *dev) {
    return dev->access_count;
}

bool mmio_get_access(struct mmio_device *dev, int index, struct reg_access *out) {
    if (index < 0 || index >= dev->access_count) {
        return false;
    }
    *out = dev->accesses[index];
    return true;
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
