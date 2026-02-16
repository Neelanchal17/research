#!/usr/bin/env python3
"""
Reference answer for: Incremental Checksum Update
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = """
void inc_cs_init(struct incremental_checksum *ics, size_t block_size) {
    ics->block_size = block_size;
}

uint32_t inc_cs_compute_full(struct incremental_checksum *ics, const uint8_t *data, size_t len) {
    uint32_t sum = 0;
    for (size_t i = 0; i < len; i++) {
        sum += data[i];
    }
    return sum;
}

uint32_t inc_cs_compute_incremental(struct incremental_checksum *ics, uint32_t old_checksum, const uint8_t *old_data, size_t old_len, const uint8_t *new_data, size_t new_len, size_t offset) {
    uint32_t old_sum = 0;
    for (size_t i = 0; i < old_len; i++) {
        old_sum += old_data[i];
    }

    uint32_t new_sum = 0;
    for (size_t i = 0; i < new_len; i++) {
        new_sum += new_data[i];
    }

    return old_checksum - old_sum + new_sum;
}

bool inc_cs_verify_incremental(struct incremental_checksum *ics, const uint8_t *full_data, size_t full_len, uint32_t checksum) {
    return inc_cs_compute_full(ics, full_data, full_len) == checksum;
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
