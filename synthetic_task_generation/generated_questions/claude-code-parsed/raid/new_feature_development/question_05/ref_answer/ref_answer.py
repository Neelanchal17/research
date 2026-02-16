#!/usr/bin/env python3
"""
Reference answer for: RAID-4/5 Subtractive Parity Update
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void xor_blocks(uint8_t *dst, uint8_t *src, size_t size) {
    for (size_t i = 0; i < size; i++) {
        dst[i] ^= src[i];
    }
}

void stripe_init(RAIDStripe *stripe, uint8_t data[NUM_DATA_DISKS][BLOCK_SIZE]) {
    memcpy(stripe->data, data, sizeof(stripe->data));
    memset(stripe->parity, 0, BLOCK_SIZE);
    for (int d = 0; d < NUM_DATA_DISKS; d++) {
        xor_blocks(stripe->parity, stripe->data[d], BLOCK_SIZE);
    }
}

IOStats stripe_update_block_subtractive(RAIDStripe *stripe, int disk_num,
                                         uint8_t *new_data) {
    IOStats stats = {0, 0};

    /* Read old data and old parity */
    uint8_t old_data[BLOCK_SIZE];
    memcpy(old_data, stripe->data[disk_num], BLOCK_SIZE);
    stats.reads++;  /* Read old data */

    uint8_t old_parity[BLOCK_SIZE];
    memcpy(old_parity, stripe->parity, BLOCK_SIZE);
    stats.reads++;  /* Read old parity */

    /* Compute new parity: P_new = P_old XOR D_old XOR D_new */
    uint8_t new_parity[BLOCK_SIZE];
    memcpy(new_parity, old_parity, BLOCK_SIZE);
    xor_blocks(new_parity, old_data, BLOCK_SIZE);
    xor_blocks(new_parity, new_data, BLOCK_SIZE);

    /* Write new data and new parity */
    memcpy(stripe->data[disk_num], new_data, BLOCK_SIZE);
    stats.writes++;  /* Write new data */

    memcpy(stripe->parity, new_parity, BLOCK_SIZE);
    stats.writes++;  /* Write new parity */

    return stats;
}

IOStats stripe_update_block_additive(RAIDStripe *stripe, int disk_num,
                                      uint8_t *new_data) {
    IOStats stats = {0, 0};

    /* Update data block first */
    memcpy(stripe->data[disk_num], new_data, BLOCK_SIZE);
    stats.writes++;

    /* Read all OTHER data blocks and compute new parity */
    uint8_t new_parity[BLOCK_SIZE];
    memset(new_parity, 0, BLOCK_SIZE);

    for (int d = 0; d < NUM_DATA_DISKS; d++) {
        if (d != disk_num) {
            xor_blocks(new_parity, stripe->data[d], BLOCK_SIZE);
            stats.reads++;  /* Read each other data block */
        }
    }
    xor_blocks(new_parity, new_data, BLOCK_SIZE);

    memcpy(stripe->parity, new_parity, BLOCK_SIZE);
    stats.writes++;  /* Write new parity */

    return stats;
}

bool stripe_verify_parity(RAIDStripe *stripe) {
    uint8_t computed[BLOCK_SIZE];
    memset(computed, 0, BLOCK_SIZE);

    for (int d = 0; d < NUM_DATA_DISKS; d++) {
        xor_blocks(computed, stripe->data[d], BLOCK_SIZE);
    }

    return memcmp(computed, stripe->parity, BLOCK_SIZE) == 0;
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
