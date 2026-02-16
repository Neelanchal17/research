#!/usr/bin/env python3
"""
Reference answer for: Journal Block Checksum Validation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void journal_block_init(JournalBlock *block) {
    memset(block->data, 0, BLOCK_SIZE);
    block->data_len = 0;
    block->stored_checksum = 0;
}

void journal_block_set_data(JournalBlock *block, const uint8_t *data, size_t len) {
    size_t copy_len = len < BLOCK_SIZE ? len : BLOCK_SIZE;
    memcpy(block->data, data, copy_len);
    block->data_len = copy_len;
}

uint32_t journal_block_calculate_checksum(JournalBlock *block) {
    uint32_t checksum = 0;
    for (size_t i = 0; i < block->data_len; i++) {
        checksum += block->data[i];
        checksum = (checksum << 1) | (checksum >> 31);
    }
    return checksum;
}

void journal_block_set_checksum(JournalBlock *block) {
    block->stored_checksum = journal_block_calculate_checksum(block);
}

bool journal_block_verify_checksum(JournalBlock *block) {
    return block->stored_checksum == journal_block_calculate_checksum(block);
}

void journal_block_corrupt_byte(JournalBlock *block, size_t offset) {
    if (offset < block->data_len) {
        block->data[offset] ^= 0xFF;
    }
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
