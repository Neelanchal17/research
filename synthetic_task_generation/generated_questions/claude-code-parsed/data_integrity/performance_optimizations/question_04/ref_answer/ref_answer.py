#!/usr/bin/env python3
"""
Reference answer for: Performance Optimizations Question 4: Inline Checksum Storage

Answer Derivation:
    This implementation provides inline checksum storage with:
    1. Data and checksum stored together in single buffer
    2. Little-endian checksum storage
    3. Verification using callback checksum function
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference C code implementation."""
    return """
/* Initialize the inline block manager */
void inline_block_init(InlineBlockManager *mgr, int block_size, int tag_size) {
    if (mgr == NULL) return;

    mgr->block_size = block_size;
    mgr->tag_size = tag_size;
}

/* Get total size of block including tag */
int inline_block_get_total_size(InlineBlockManager *mgr) {
    if (mgr == NULL) return 0;

    return mgr->block_size + mgr->tag_size;
}

/* Write data and checksum to buffer in inline format */
void inline_block_write(InlineBlockManager *mgr, uint8_t *buffer, const uint8_t *data, uint32_t checksum) {
    if (mgr == NULL || buffer == NULL || data == NULL) return;

    /* Copy data */
    memcpy(buffer, data, mgr->block_size);

    /* Write checksum in little-endian format */
    uint8_t *tag_ptr = buffer + mgr->block_size;
    tag_ptr[0] = (uint8_t)(checksum & 0xFF);
    tag_ptr[1] = (uint8_t)((checksum >> 8) & 0xFF);
    tag_ptr[2] = (uint8_t)((checksum >> 16) & 0xFF);
    tag_ptr[3] = (uint8_t)((checksum >> 24) & 0xFF);

    /* Zero padding */
    tag_ptr[4] = 0;
    tag_ptr[5] = 0;
    tag_ptr[6] = 0;
    tag_ptr[7] = 0;
}

/* Read and extract data pointer and checksum from buffer */
InlineReadResult inline_block_read(InlineBlockManager *mgr, const uint8_t *buffer) {
    InlineReadResult result = {false, NULL, 0};

    if (mgr == NULL || buffer == NULL) return result;

    /* Data pointer is the start of buffer */
    result.data = buffer;

    /* Read checksum from little-endian format */
    const uint8_t *tag_ptr = buffer + mgr->block_size;
    result.checksum = (uint32_t)tag_ptr[0] |
                      ((uint32_t)tag_ptr[1] << 8) |
                      ((uint32_t)tag_ptr[2] << 16) |
                      ((uint32_t)tag_ptr[3] << 24);

    result.success = true;
    return result;
}

/* Verify the inline block by computing and comparing checksum */
bool inline_block_verify(InlineBlockManager *mgr, const uint8_t *buffer, uint32_t (*compute_checksum)(const uint8_t*, size_t)) {
    if (mgr == NULL || buffer == NULL || compute_checksum == NULL) return false;

    /* Read stored checksum */
    InlineReadResult read_result = inline_block_read(mgr, buffer);
    if (!read_result.success) return false;

    /* Compute checksum of data portion */
    uint32_t computed = compute_checksum(buffer, mgr->block_size);

    /* Compare */
    return (computed == read_result.checksum);
}

/* Calculate space overhead percentage */
double inline_block_calculate_overhead(InlineBlockManager *mgr) {
    if (mgr == NULL) return 0.0;

    int total_size = mgr->block_size + mgr->tag_size;
    if (total_size == 0) return 0.0;

    return ((double)mgr->tag_size / (double)total_size) * 100.0;
}
"""


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
