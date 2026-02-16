#!/usr/bin/env python3
"""
Reference answer for: Partial Block Checksum Error
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
#include <stdint.h>
#include <stddef.h>
#include <string.h>

/* Kernel compatibility types */
typedef uint8_t u8;
typedef uint32_t u32;

/* Compute CRC32 checksum over entire buffer */
u32 compute_crc32(const u8 *data, size_t len) {
    u32 crc = 0xFFFFFFFF;
    for (size_t i = 0; i < len; i++) {
        crc ^= data[i];
        for (int j = 0; j < 8; j++) {
            crc = (crc >> 1) ^ (0xEDB88320 & -(crc & 1));
        }
    }
    return crc ^ 0xFFFFFFFF;
}

/* Generate metadata for a block - compute checksum over ENTIRE buffer */
void generate_metadata(const u8 *block, size_t len, u64 sequence, struct integrity_metadata *meta) {
    meta->sequence = sequence;
    meta->flags = 0;
    /* Compute checksum over the ENTIRE buffer, not just partial data */
    meta->checksum = compute_crc32(block, len);
}

/* Verify metadata by recomputing checksum over entire buffer */
bool verify_metadata(const u8 *block, size_t len, const struct integrity_metadata *meta, u64 expected_seq) {
    /* Check sequence number */
    if (meta->sequence != expected_seq) {
        return false;
    }

    /* Recompute checksum over ENTIRE buffer */
    u32 computed = compute_crc32(block, len);
    return computed == meta->checksum;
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
