#!/usr/bin/env python3
"""
Reference answer for: Physical ID Storage
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = """
static uint32_t compute_block_checksum(const uint8_t *data, size_t len) {
    uint32_t sum = 0;
    for (size_t i = 0; i < len; i++) {
        sum += data[i];
    }
    return sum;
}

void physical_block_init(struct physical_block *block, uint32_t disk_id, uint32_t sector, const uint8_t *data, size_t len) {
    block->disk_id = disk_id;
    block->sector = sector;
    block->data_len = len;
    memcpy(block->data, data, len);
    block->checksum = compute_block_checksum(data, len);
}

size_t physical_block_serialize(const struct physical_block *block, uint8_t *buffer) {
    memcpy(buffer, &block->disk_id, 4);
    memcpy(buffer + 4, &block->sector, 4);
    memcpy(buffer + 8, &block->checksum, 4);
    memcpy(buffer + BLOCK_HEADER_SIZE, block->data, block->data_len);
    return BLOCK_HEADER_SIZE + block->data_len;
}

bool physical_block_deserialize(struct physical_block *block, const uint8_t *buffer, size_t len) {
    if (len < BLOCK_HEADER_SIZE) return false;
    memcpy(&block->disk_id, buffer, 4);
    memcpy(&block->sector, buffer + 4, 4);
    memcpy(&block->checksum, buffer + 8, 4);
    block->data_len = len - BLOCK_HEADER_SIZE;
    memcpy(block->data, buffer + BLOCK_HEADER_SIZE, block->data_len);
    return true;
}

bool physical_block_verify_location(const struct physical_block *block, uint32_t expected_disk, uint32_t expected_sector) {
    return block->disk_id == expected_disk && block->sector == expected_sector;
}

bool physical_block_verify_checksum(const struct physical_block *block) {
    uint32_t computed = compute_block_checksum(block->data, block->data_len);
    return computed == block->checksum;
}
"""

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)


if __name__ == "__main__":
    print(get_reference_answer())
