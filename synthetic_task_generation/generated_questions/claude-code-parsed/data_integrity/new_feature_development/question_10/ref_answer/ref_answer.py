#!/usr/bin/env python3
"""
Reference answer for: Disk Scrubber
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

void scrubber_init(struct disk_scrubber *scrubber, uint8_t *(*read_func)(uint32_t), uint32_t (*checksum_func)(uint32_t)) {
    scrubber->read_block = read_func;
    scrubber->get_checksum = checksum_func;
    scrubber->total_scrubbed = 0;
    scrubber->corrupted_count = 0;
    scrubber->error_count = 0;
}

struct scrub_result scrubber_scrub_block(struct disk_scrubber *scrubber, uint32_t block_id) {
    struct scrub_result result;
    result.block_id = block_id;

    uint8_t *data = scrubber->read_block(block_id);
    if (data == NULL) {
        result.status = SCRUB_STATUS_ERROR;
        scrubber->error_count++;
        snprintf(result.details, 64, "Read error");
        return result;
    }

    uint32_t expected = scrubber->get_checksum(block_id);
    uint32_t computed = compute_checksum(data, 12);

    scrubber->total_scrubbed++;

    if (computed == expected) {
        result.status = SCRUB_STATUS_OK;
        snprintf(result.details, 64, "OK");
    } else {
        result.status = SCRUB_STATUS_CORRUPTED;
        scrubber->corrupted_count++;
        snprintf(result.details, 64, "Checksum mismatch");
    }

    return result;
}

void scrubber_scrub_range(struct disk_scrubber *scrubber, uint32_t start, uint32_t end, struct scrub_result *results) {
    for (uint32_t i = start; i < end; i++) {
        results[i - start] = scrubber_scrub_block(scrubber, i);
    }
}

void scrubber_get_report(struct disk_scrubber *scrubber, uint32_t *total, uint32_t *corrupted, uint32_t *errors) {
    *total = scrubber->total_scrubbed;
    *corrupted = scrubber->corrupted_count;
    *errors = scrubber->error_count;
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
