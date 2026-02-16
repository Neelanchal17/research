#!/usr/bin/env python3
"""
Reference answer for: Lost Write Detection
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = """
static uint32_t compute_checksum(const uint8_t *data, size_t len) {
    uint32_t sum = 0;
    for (size_t i = 0; i < len; i++) {
        sum += data[i];
    }
    return sum;
}

void lwd_init(struct lost_write_detector *det) {
    memset(det->data_blocks, 0, sizeof(det->data_blocks));
    memset(det->block_sizes, 0, sizeof(det->block_sizes));
    memset(det->parent_info, 0, sizeof(det->parent_info));
}

bool lwd_write_block(struct lost_write_detector *det, uint32_t block_id, const uint8_t *data, size_t len) {
    if (block_id >= 1024) return false;

    if (det->data_blocks[block_id] != NULL) {
        free(det->data_blocks[block_id]);
    }

    det->data_blocks[block_id] = malloc(len);
    if (det->data_blocks[block_id] == NULL) return false;

    memcpy(det->data_blocks[block_id], data, len);
    det->block_sizes[block_id] = len;
    det->parent_info[block_id].checksum = compute_checksum(data, len);
    det->parent_info[block_id].version++;

    return true;
}

bool lwd_read_and_verify(struct lost_write_detector *det, uint32_t block_id, uint8_t **data, size_t *len) {
    if (block_id >= 1024 || det->data_blocks[block_id] == NULL) return false;

    *data = det->data_blocks[block_id];
    *len = det->block_sizes[block_id];

    uint32_t computed = compute_checksum(*data, *len);
    return computed == det->parent_info[block_id].checksum;
}

void lwd_simulate_lost_write(struct lost_write_detector *det, uint32_t block_id) {
    if (block_id >= 1024 || det->data_blocks[block_id] == NULL) return;
    det->parent_info[block_id].checksum ^= 0xDEADBEEF;
}

bool lwd_detect_lost_write(struct lost_write_detector *det, uint32_t block_id) {
    if (block_id >= 1024 || det->data_blocks[block_id] == NULL) return false;

    uint32_t computed = compute_checksum(det->data_blocks[block_id], det->block_sizes[block_id]);
    return computed != det->parent_info[block_id].checksum;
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
