#!/usr/bin/env python3
"""
Reference answer for: 520-Byte Sector Alignment Bug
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
typedef uint64_t u64;

#define SECTOR_SIZE 512
#define CHECKSUM_SIZE 8
#define PHYSICAL_SECTOR 520

/* Compute checksum for data verification */
u32 compute_checksum(const u8 *data, size_t len) {
    u32 sum = 0;
    for (size_t i = 0; i < len; i++) {
        sum += data[i];
    }
    return sum;
}

/* Scrub verify function - verifies data integrity using stored checksum */
int scrub_verify(struct scrub_context *ctx) {
    if (ctx->size == 0 || ctx->data == NULL) {
        /* Empty data with zero checksum is valid */
        return (ctx->stored_checksum == 0) ? 0 : -1;
    }

    u32 computed = compute_checksum(ctx->data, ctx->size);
    if (computed != ctx->stored_checksum) {
        ctx->error_count++;
        return -1;  /* Corruption detected */
    }
    return 0;  /* Data verified OK */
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
