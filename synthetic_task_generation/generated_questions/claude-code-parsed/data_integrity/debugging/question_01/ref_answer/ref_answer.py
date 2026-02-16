#!/usr/bin/env python3
"""
Reference answer for: Endianness Bug in dm-integrity Checksum
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>

/* Kernel compatibility types */
typedef uint8_t u8;
typedef uint32_t u32;

/* Endianness conversion helpers */
static inline u32 cpu_to_le32(u32 val) {
    u8 *p = (u8 *)&val;
    return ((u32)p[0]) | ((u32)p[1] << 8) | ((u32)p[2] << 16) | ((u32)p[3] << 24);
}

static inline u32 le32_to_cpu(u32 val) {
    return cpu_to_le32(val);  /* Symmetric for little-endian */
}

static inline u32 get_unaligned_le32(const void *p) {
    const u8 *bytes = (const u8 *)p;
    return ((u32)bytes[0]) | ((u32)bytes[1] << 8) |
           ((u32)bytes[2] << 16) | ((u32)bytes[3] << 24);
}

u32 compute_checksum(const void *data, size_t len) {
    const u8 *bytes = (const u8 *)data;
    u32 cs = 0;
    for (size_t i = 0; i + 4 <= len; i += 4) {
        /* Use little-endian interpretation for cross-architecture consistency */
        cs ^= get_unaligned_le32(bytes + i);
    }
    return cs;
}

bool verify_block(const void *data, size_t len, u32 stored_cs) {
    u32 computed = compute_checksum(data, len);
    /* Convert stored checksum from little-endian to CPU format for comparison */
    u32 stored_le = le32_to_cpu(stored_cs);
    return computed == stored_le;
}
'''

def get_reference_answer() -> dict:
    """Return the reference answer."""
    return {
        "answer": MCQ_ANSWER,
        "code": REFERENCE_CODE
    }


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=MCQ_ANSWER, code=REFERENCE_CODE)


if __name__ == "__main__":
    ans = get_reference_answer()
    print(f"MCQ Answer: {ans['answer']}")
    print(f"Reference Code:\n{ans['code']}")
