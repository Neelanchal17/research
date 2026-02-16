#!/usr/bin/env python3
"""
Reference answer for: Flash SSD New Feature - Question 02
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
// Simple CRC32 lookup table approach
static uint32_t crc_table[256];
static int crc_table_initialized = 0;

static void init_crc_table() {
    if (crc_table_initialized) return;
    for (uint32_t i = 0; i < 256; i++) {
        uint32_t crc = i;
        for (int j = 0; j < 8; j++) {
            if (crc & 1)
                crc = (crc >> 1) ^ 0xEDB88320;
            else
                crc >>= 1;
        }
        crc_table[i] = crc;
    }
    crc_table_initialized = 1;
}

static uint32_t compute_checksum(const char *data, int len) {
    init_crc_table();
    uint32_t crc = 0xFFFFFFFF;
    for (int i = 0; i < len; i++) {
        crc = crc_table[(crc ^ (uint8_t)data[i]) & 0xFF] ^ (crc >> 8);
    }
    return crc ^ 0xFFFFFFFF;
}

static int *data_lens = NULL;

void ps_init(ProtectedStorage *ps, int num_pages) {
    ps->num_pages = num_pages;
    ps->data = (char **)calloc(num_pages, sizeof(char *));
    ps->checksums = (uint32_t *)calloc(num_pages, sizeof(uint32_t));
    data_lens = (int *)calloc(num_pages, sizeof(int));
    ps->reads_total = 0;
    ps->corruptions_detected = 0;
}

bool ps_write(ProtectedStorage *ps, int page, const char *data, int len) {
    if (page < 0 || page >= ps->num_pages) return false;
    if (ps->data[page]) free(ps->data[page]);
    ps->data[page] = (char *)malloc(len + 1);
    memcpy(ps->data[page], data, len);
    ps->data[page][len] = 0;
    data_lens[page] = len;
    ps->checksums[page] = compute_checksum(data, len);
    return true;
}

bool ps_read(ProtectedStorage *ps, int page, char *out_data, int *out_len) {
    if (page < 0 || page >= ps->num_pages || !ps->data[page]) return false;
    ps->reads_total++;
    int len = data_lens[page];
    uint32_t current_checksum = compute_checksum(ps->data[page], len);
    if (current_checksum != ps->checksums[page]) {
        ps->corruptions_detected++;
        return false;
    }
    memcpy(out_data, ps->data[page], len);
    out_data[len] = 0;
    *out_len = len;
    return true;
}

bool ps_detect_corruption(ProtectedStorage *ps, int page) {
    if (page < 0 || page >= ps->num_pages || !ps->data[page]) return false;
    int len = data_lens[page];
    uint32_t current_checksum = compute_checksum(ps->data[page], len);
    return current_checksum != ps->checksums[page];
}

void ps_inject_corruption(ProtectedStorage *ps, int page) {
    if (page >= 0 && page < ps->num_pages && ps->data[page]) {
        ps->data[page][0] ^= 0xFF;
    }
}

void ps_get_stats(ProtectedStorage *ps, int *reads, int *corruptions) {
    *reads = ps->reads_total;
    *corruptions = ps->corruptions_detected;
}

void ps_destroy(ProtectedStorage *ps) {
    for (int i = 0; i < ps->num_pages; i++) {
        if (ps->data[i]) free(ps->data[i]);
    }
    free(ps->data);
    free(ps->checksums);
    if (data_lens) free(data_lens);
    data_lens = NULL;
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
