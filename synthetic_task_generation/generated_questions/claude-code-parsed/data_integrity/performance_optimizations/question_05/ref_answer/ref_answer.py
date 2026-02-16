#!/usr/bin/env python3
"""
Reference answer for: Performance Optimizations Question 5: Incremental Checksum
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
u32 compute_full_checksum(const u8 *data, size_t len) {
    u32 result = 0;
    size_t i = 0;

    while (i + 4 <= len) {
        u32 chunk = ((u32)data[i] << 24) |
                    ((u32)data[i + 1] << 16) |
                    ((u32)data[i + 2] << 8) |
                    ((u32)data[i + 3]);
        result ^= chunk;
        i += 4;
    }

    return result;
}

u32 update_checksum_incremental(u32 old_checksum, const u8 *old_data,
                                 const u8 *new_data, size_t data_len,
                                 size_t offset) {
    /* Compute XOR contribution of old data */
    u32 old_contrib = compute_full_checksum(old_data, data_len);

    /* Compute XOR contribution of new data */
    u32 new_contrib = compute_full_checksum(new_data, data_len);

    /* new_checksum = old_checksum ^ old_contrib ^ new_contrib
     * This works because:
     * - old_checksum includes old_contrib
     * - XORing old_contrib removes it
     * - XORing new_contrib adds the new data's contribution
     */
    return old_checksum ^ old_contrib ^ new_contrib;
}

u32 update_checksum_range(u8 *block, u32 old_checksum, size_t offset,
                          const u8 *new_data, size_t new_len) {
    /* Save old data at the offset */
    u8 *old_data = (u8 *)malloc(new_len);
    if (!old_data) {
        return old_checksum;  /* Fallback on allocation failure */
    }
    memcpy(old_data, block + offset, new_len);

    /* Compute incremental update */
    u32 new_checksum = update_checksum_incremental(old_checksum, old_data,
                                                    new_data, new_len, offset);

    /* Copy new data into block */
    memcpy(block + offset, new_data, new_len);

    free(old_data);
    return new_checksum;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
