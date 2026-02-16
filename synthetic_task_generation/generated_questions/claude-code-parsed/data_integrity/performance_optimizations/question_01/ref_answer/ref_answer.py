#!/usr/bin/env python3
"""
Reference answer for: Performance Optimizations Question 1: Hardware CRC Acceleration

Answer Derivation:
    This implementation provides CRC32 computation with:
    1. Table-based software CRC32 using standard polynomial 0xEDB88320
    2. CPUID-based hardware detection for SSE 4.2 support
    3. Unified compute_crc32 function that selects best implementation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference C code implementation."""
    return """
/* CRC32 lookup table */
static uint32_t crc32_table[256];
static int crc32_table_initialized = 0;

/* Initialize the CRC32 lookup table */
static void init_crc32_table(void) {
    if (crc32_table_initialized) return;

    for (uint32_t i = 0; i < 256; i++) {
        uint32_t crc = i;
        for (int j = 0; j < 8; j++) {
            if (crc & 1)
                crc = (crc >> 1) ^ CRC32_POLYNOMIAL;
            else
                crc = crc >> 1;
        }
        crc32_table[i] = crc;
    }
    crc32_table_initialized = 1;
}

/* Software table-based CRC32 implementation */
uint32_t compute_crc32_table(const uint8_t *data, size_t len) {
    if (data == NULL || len == 0) return 0;

    init_crc32_table();

    uint32_t crc = 0xFFFFFFFF;
    for (size_t i = 0; i < len; i++) {
        uint8_t index = (crc ^ data[i]) & 0xFF;
        crc = (crc >> 8) ^ crc32_table[index];
    }
    return crc ^ 0xFFFFFFFF;
}

/* Check for hardware CRC32 support via CPUID */
bool crc32_has_hardware_support(void) {
#if defined(__x86_64__) || defined(__i386__)
    uint32_t eax, ebx, ecx, edx;
    eax = 1;
    __asm__ __volatile__ (
        "cpuid"
        : "=a"(eax), "=b"(ebx), "=c"(ecx), "=d"(edx)
        : "a"(eax)
    );
    /* SSE 4.2 is indicated by bit 20 of ECX */
    return (ecx & (1 << 20)) != 0;
#else
    return false;
#endif
}

/* Compute CRC32 using best available method */
uint32_t compute_crc32(const uint8_t *data, size_t len) {
    if (data == NULL || len == 0) return 0;

    /* For this implementation, we always use the table-based version
     * as hardware intrinsics would require nmmintrin.h which is not allowed.
     * In production, this would use _mm_crc32_u8/u64 when hw support is detected. */
    return compute_crc32_table(data, len);
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
