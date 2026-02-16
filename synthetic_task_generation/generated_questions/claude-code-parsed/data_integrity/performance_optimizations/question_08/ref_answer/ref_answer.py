#!/usr/bin/env python3
"""
Reference answer for: Performance Optimizations Question 8: Vectorized XOR Checksum
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
u32 xor_checksum_scalar(const u8 *data, size_t len) {
    u32 result = 0;
    size_t i = 0;

    /* Process 4 bytes at a time */
    while (i + 4 <= len) {
        u32 chunk = ((u32)data[i] << 24) |
                    ((u32)data[i + 1] << 16) |
                    ((u32)data[i + 2] << 8) |
                    ((u32)data[i + 3]);
        result ^= chunk;
        i += 4;
    }

    return result;
}

u32 reduce_64_to_32(u64 acc) {
    /* XOR high 32 bits with low 32 bits */
    u32 high = (u32)(acc >> 32);
    u32 low = (u32)(acc & 0xFFFFFFFF);
    return high ^ low;
}

u32 xor_checksum_vectorized(const u8 *data, size_t len) {
    u64 acc64 = 0;
    size_t i = 0;

    /* Process 8 bytes at a time */
    while (i + 8 <= len) {
        u64 chunk = ((u64)data[i] << 56) |
                    ((u64)data[i + 1] << 48) |
                    ((u64)data[i + 2] << 40) |
                    ((u64)data[i + 3] << 32) |
                    ((u64)data[i + 4] << 24) |
                    ((u64)data[i + 5] << 16) |
                    ((u64)data[i + 6] << 8) |
                    ((u64)data[i + 7]);
        acc64 ^= chunk;
        i += 8;
    }

    /* Reduce 64-bit accumulator to 32-bit */
    u32 result = reduce_64_to_32(acc64);

    /* Handle any remaining 4-byte chunk */
    if (i + 4 <= len) {
        u32 chunk = ((u32)data[i] << 24) |
                    ((u32)data[i + 1] << 16) |
                    ((u32)data[i + 2] << 8) |
                    ((u32)data[i + 3]);
        result ^= chunk;
        i += 4;
    }

    return result;
}

u32 xor_checksum_fast(const u8 *data, size_t len) {
    /* Use vectorized for data >= 64 bytes */
    if (len >= 64) {
        /* Align length to multiple of 8 for vectorized */
        size_t vec_len = len - (len % 8);
        u32 result = xor_checksum_vectorized(data, vec_len);

        /* Handle remainder with scalar */
        if (vec_len < len) {
            size_t remaining = len - vec_len;
            remaining = remaining - (remaining % 4);
            if (remaining > 0) {
                result ^= xor_checksum_scalar(data + vec_len, remaining);
            }
        }
        return result;
    }

    /* For smaller data, use scalar */
    size_t scalar_len = len - (len % 4);
    return xor_checksum_scalar(data, scalar_len);
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
