#!/usr/bin/env python3
"""
Reference answer for: Performance Optimizations Question 9: Lazy Checksum Verification
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
/* Compute XOR checksum over 32-bit words */
static uint32_t compute_xor_checksum(const uint8_t *data, size_t len) {
    uint32_t cs = 0;
    const uint32_t *words = (const uint32_t *)data;
    for (size_t i = 0; i < len / 4; i++) {
        cs ^= words[i];
    }
    return cs;
}

void lazy_block_init(LazyBlock *block, uint32_t stored_checksum, const uint8_t *data, size_t data_len) {
    if (data_len > MAX_BLOCK_SIZE) {
        data_len = MAX_BLOCK_SIZE;
    }
    memcpy(block->data, data, data_len);
    block->data_len = data_len;
    block->stored_checksum = stored_checksum;
    block->verified = false;
    block->valid = false;
}

bool lazy_block_verify(LazyBlock *block) {
    if (block->verified) {
        return block->valid;
    }

    uint32_t computed = compute_xor_checksum(block->data, block->data_len);
    block->valid = (computed == block->stored_checksum);
    block->verified = true;

    return block->valid;
}

const uint8_t* lazy_block_get_data(LazyBlock *block, bool force_verify) {
    if (force_verify && !block->verified) {
        if (!lazy_block_verify(block)) {
            return NULL;
        }
    }
    if (force_verify && !block->valid) {
        return NULL;
    }
    return block->data;
}

bool lazy_block_is_verified(LazyBlock *block) {
    return block->verified;
}

void lazy_block_reset(LazyBlock *block) {
    block->verified = false;
    block->valid = false;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
