#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 4: Device Register Interface
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void regs_init(struct device_regs *regs, uintptr_t base_address) {
    regs->base_address = base_address;
    regs->status = 0;
    regs->command = 0;
    regs->data = 0;
    regs->config = 0;
}

uint32_t regs_read_status(struct device_regs *regs) {
    return regs->status;
}

void regs_write_command(struct device_regs *regs, uint32_t value) {
    regs->command = value;
}

uint32_t regs_read_data(struct device_regs *regs) {
    return regs->data;
}

void regs_write_data(struct device_regs *regs, uint32_t value) {
    regs->data = value;
}

uint32_t regs_read_config(struct device_regs *regs) {
    return regs->config;
}

void regs_write_config(struct device_regs *regs, uint32_t value) {
    regs->config = value;
}

uintptr_t regs_get_address(struct device_regs *regs, const char *reg_name) {
    if (strcmp(reg_name, "STATUS") == 0) {
        return regs->base_address + REG_STATUS;
    } else if (strcmp(reg_name, "COMMAND") == 0) {
        return regs->base_address + REG_COMMAND;
    } else if (strcmp(reg_name, "DATA") == 0) {
        return regs->base_address + REG_DATA;
    } else if (strcmp(reg_name, "CONFIG") == 0) {
        return regs->base_address + REG_CONFIG;
    }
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
