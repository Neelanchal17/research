#!/usr/bin/env python3
"""
Reference answer for: The 'Matrix' Ticker Driver
"""

REFERENCE_IMPLEMENTATION = '''
#include <stdint.h>

// Definitions based on documentation
#define MT80_BASE_PORT  0x3F0
#define MT80_STATUS     (MT80_BASE_PORT + 0)
#define MT80_DATA       (MT80_BASE_PORT + 1)

#define STATUS_READY    (1 << 0) // 0x01
#define STATUS_BUSY     (1 << 7) // 0x80

// Helpers (assumed to be provided)
extern uint8_t inb(uint16_t port);
extern void outb(uint16_t port, uint8_t data);

void mt80_print_char(char c) {
    uint8_t status;

    // 1. Polling Loop
    // We must wait until the device is in a writable state.
    while (1) {
        // Read the status register
        status = inb(MT80_STATUS);

        // Check if device is READY (Bit 0 == 1) AND NOT BUSY (Bit 7 == 0)
        int is_ready = (status & STATUS_READY);
        int is_busy  = (status & STATUS_BUSY);

        if (is_ready && !is_busy) {
            break; // Safe to write
        }
    }

    // 2. Write Data
    outb(MT80_DATA, (uint8_t)c);
}
'''

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION

if __name__ == "__main__":
    print(get_reference_answer())
