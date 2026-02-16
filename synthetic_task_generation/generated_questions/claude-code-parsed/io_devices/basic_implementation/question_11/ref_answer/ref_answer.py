#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 11: Port I/O Abstraction
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void pio_init(struct port_io *pio) {
    memset(pio->port_space, 0, PORT_SPACE_SIZE);
}

void pio_outb(struct port_io *pio, uint16_t port, uint8_t value) {
    pio->port_space[port] = value;
}

uint8_t pio_inb(struct port_io *pio, uint16_t port) {
    return pio->port_space[port];
}

void pio_outw(struct port_io *pio, uint16_t port, uint16_t value) {
    /* Little-endian: low byte first */
    pio->port_space[port] = value & 0xFF;
    pio->port_space[port + 1] = (value >> 8) & 0xFF;
}

uint16_t pio_inw(struct port_io *pio, uint16_t port) {
    return pio->port_space[port] | ((uint16_t)pio->port_space[port + 1] << 8);
}

void pio_outl(struct port_io *pio, uint16_t port, uint32_t value) {
    /* Little-endian: low byte first */
    pio->port_space[port] = value & 0xFF;
    pio->port_space[port + 1] = (value >> 8) & 0xFF;
    pio->port_space[port + 2] = (value >> 16) & 0xFF;
    pio->port_space[port + 3] = (value >> 24) & 0xFF;
}

uint32_t pio_inl(struct port_io *pio, uint16_t port) {
    return pio->port_space[port] |
           ((uint32_t)pio->port_space[port + 1] << 8) |
           ((uint32_t)pio->port_space[port + 2] << 16) |
           ((uint32_t)pio->port_space[port + 3] << 24);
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
