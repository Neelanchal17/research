#!/usr/bin/env python3
"""
Reference answer for: Performance Optimizations Question 10: Copy-Checksum Fusion
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void copy_checksum_init(CopyChecksumCtx *ctx) {
    ctx->accumulated_checksum = 0;
    ctx->total_bytes = 0;
}

uint32_t copy_with_checksum(CopyChecksumCtx *ctx, void *dst, const void *src, size_t len) {
    uint32_t cs = 0;
    const uint32_t *src32 = (const uint32_t *)src;
    uint32_t *dst32 = (uint32_t *)dst;
    size_t i;

    /* Single pass: copy and XOR checksum */
    for (i = 0; i + 4 <= len; i += 4) {
        uint32_t val = src32[i / 4];
        dst32[i / 4] = val;
        cs ^= val;
    }

    /* Handle remaining bytes */
    for (; i < len; i++) {
        ((uint8_t *)dst)[i] = ((const uint8_t *)src)[i];
    }

    return cs;
}

uint32_t copy_checksum_verify(CopyChecksumCtx *ctx, const void *dst, const void *src, size_t len, uint32_t expected) {
    uint32_t computed = copy_with_checksum(ctx, (void *)dst, src, len);
    return (computed == expected) ? 0 : 1;
}

void copy_checksum_streaming_start(CopyChecksumCtx *ctx) {
    ctx->accumulated_checksum = 0;
    ctx->total_bytes = 0;
}

void copy_checksum_streaming_add(CopyChecksumCtx *ctx, void *dst, const void *src, size_t len) {
    const uint32_t *src32 = (const uint32_t *)src;
    uint32_t *dst32 = (uint32_t *)dst;
    size_t i;

    /* Single pass: copy and XOR checksum */
    for (i = 0; i + 4 <= len; i += 4) {
        uint32_t val = src32[i / 4];
        dst32[i / 4] = val;
        ctx->accumulated_checksum ^= val;
    }

    /* Handle remaining bytes */
    for (; i < len; i++) {
        ((uint8_t *)dst)[i] = ((const uint8_t *)src)[i];
    }

    ctx->total_bytes += len;
}

uint32_t copy_checksum_streaming_finish(CopyChecksumCtx *ctx) {
    return ctx->accumulated_checksum;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
