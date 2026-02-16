#!/usr/bin/env python3
"""
Reference answer for: 16-bit CRC Implementation Answer Derivation: CRC-16 uses polynomial division with generator like 0x1021 (CRC-16-CCITT). Table-driven version for performance. Better error detection than XOR/Fletcher but slower without table.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """CRC-16 Implementation (table-driven for performance): ```c
#define CRC16_POLY 0x1021
uint16_t crc16_table[256]; void init_table() { for (int i = 0; i < 256; i++) { uint16_t crc = i << 8; for (int j = 0; j < 8; j++) crc = (crc & 0x8000) ? (crc << 1) ^ CRC16_POLY: crc << 1; crc16_table[i] = crc; }
} uint16_t crc16(FILE *fp) { uint16_t crc = 0xFFFF; int b; while ((b = fgetc(fp)) != EOF) crc = (crc << 8) ^ crc16_table[((crc >> 8) ^ b) & 0xFF]; return crc;
}
``` Performance: CRC with table is ~1.2x slower than XOR
Checking: Detects ALL single/double-bit errors, most burst errors
CRC is preferred for critical data despite overhead."""


if __name__ == "__main__":
    print(get_reference_answer())
