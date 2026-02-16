#!/usr/bin/env python3
"""
Reference answer for: RAID-4 Full Stripe Write
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void raid4_init(RAID4Array *array, int num_data_disks, int blocks_per_disk) {
    array->num_data_disks = num_data_disks;
    array->parity_disk = num_data_disks;  /* Parity on last disk */
    array->blocks_per_disk = blocks_per_disk;
    memset(array->disks, 0, sizeof(array->disks));
}

RAID4IOStats raid4_write_full_stripe(RAID4Array *array, int stripe_num,
                                      uint8_t *data_blocks[]) {
    RAID4IOStats stats = {0, 0, 0, 0};

    /* Write all data blocks */
    for (int d = 0; d < array->num_data_disks; d++) {
        memcpy(array->disks[d][stripe_num], data_blocks[d], BLOCK_SIZE);
        stats.data_writes++;
    }

    /* Compute parity by XORing all data blocks */
    uint8_t parity[BLOCK_SIZE];
    memset(parity, 0, BLOCK_SIZE);
    for (int d = 0; d < array->num_data_disks; d++) {
        for (int i = 0; i < BLOCK_SIZE; i++) {
            parity[i] ^= data_blocks[d][i];
        }
    }

    /* Write parity */
    memcpy(array->disks[array->parity_disk][stripe_num], parity, BLOCK_SIZE);
    stats.parity_writes++;

    return stats;
}

RAID4IOStats raid4_write_partial(RAID4Array *array, int stripe_num,
                                  int data_disk, uint8_t *new_data) {
    RAID4IOStats stats = {0, 0, 0, 0};

    /* Read old data */
    uint8_t old_data[BLOCK_SIZE];
    memcpy(old_data, array->disks[data_disk][stripe_num], BLOCK_SIZE);
    stats.data_reads++;

    /* Read old parity */
    uint8_t old_parity[BLOCK_SIZE];
    memcpy(old_parity, array->disks[array->parity_disk][stripe_num], BLOCK_SIZE);
    stats.parity_reads++;

    /* Compute new parity: P_new = P_old XOR D_old XOR D_new */
    uint8_t new_parity[BLOCK_SIZE];
    for (int i = 0; i < BLOCK_SIZE; i++) {
        new_parity[i] = old_parity[i] ^ old_data[i] ^ new_data[i];
    }

    /* Write new data */
    memcpy(array->disks[data_disk][stripe_num], new_data, BLOCK_SIZE);
    stats.data_writes++;

    /* Write new parity */
    memcpy(array->disks[array->parity_disk][stripe_num], new_parity, BLOCK_SIZE);
    stats.parity_writes++;

    return stats;
}

RAID4IOStats raid4_read_full_stripe(RAID4Array *array, int stripe_num,
                                     uint8_t *data_out[]) {
    RAID4IOStats stats = {0, 0, 0, 0};

    for (int d = 0; d < array->num_data_disks; d++) {
        memcpy(data_out[d], array->disks[d][stripe_num], BLOCK_SIZE);
        stats.data_reads++;
    }

    return stats;
}

bool raid4_verify_stripe(RAID4Array *array, int stripe_num) {
    uint8_t computed_parity[BLOCK_SIZE];
    memset(computed_parity, 0, BLOCK_SIZE);

    /* XOR all data blocks */
    for (int d = 0; d < array->num_data_disks; d++) {
        for (int i = 0; i < BLOCK_SIZE; i++) {
            computed_parity[i] ^= array->disks[d][stripe_num][i];
        }
    }

    /* Compare with stored parity */
    return memcmp(computed_parity,
                  array->disks[array->parity_disk][stripe_num],
                  BLOCK_SIZE) == 0;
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
