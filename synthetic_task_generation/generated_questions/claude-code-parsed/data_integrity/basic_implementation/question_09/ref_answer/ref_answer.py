#!/usr/bin/env python3
"""
Reference answer for: 520-Byte Sector Formatter
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = """
static uint32_t compute_sector_checksum(const uint8_t *data, size_t len) {
    uint32_t sum = 0;
    for (size_t i = 0; i < len; i++) {
        sum += data[i];
    }
    return sum;
}

void format_sector(struct sector_520 *sector, const uint8_t *data, size_t len, uint16_t disk_id, uint16_t sector_num) {
    memset(sector->data, 0, DATA_SIZE);
    if (len > DATA_SIZE) len = DATA_SIZE;
    memcpy(sector->data, data, len);
    sector->disk_id = disk_id;
    sector->sector_num = sector_num;
    sector->checksum = compute_sector_checksum(sector->data, DATA_SIZE);
}

bool parse_sector(const uint8_t *raw, struct sector_520 *sector) {
    memcpy(sector->data, raw, DATA_SIZE);
    memcpy(&sector->checksum, raw + DATA_SIZE, 4);
    memcpy(&sector->disk_id, raw + DATA_SIZE + 4, 2);
    memcpy(&sector->sector_num, raw + DATA_SIZE + 6, 2);
    return true;
}

bool verify_sector(const struct sector_520 *sector, uint16_t expected_disk, uint16_t expected_sector, bool *checksum_ok, bool *location_ok) {
    uint32_t computed = compute_sector_checksum(sector->data, DATA_SIZE);
    *checksum_ok = (computed == sector->checksum);
    *location_ok = (sector->disk_id == expected_disk && sector->sector_num == expected_sector);
    return *checksum_ok && *location_ok;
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
