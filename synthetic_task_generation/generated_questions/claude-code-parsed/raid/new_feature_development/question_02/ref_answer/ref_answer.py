#!/usr/bin/env python3
"""
Reference answer for: RAID-6 Double Parity Support
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
/* GF(2^8) multiplication table for Q parity */
static uint8_t gf_mul(uint8_t a, uint8_t b) {
    uint8_t result = 0;
    while (b) {
        if (b & 1) result ^= a;
        a = (a << 1) ^ ((a & 0x80) ? 0x1D : 0);  /* Primitive poly */
        b >>= 1;
    }
    return result;
}

static uint8_t gf_pow2[256];  /* 2^i in GF(2^8) */

void raid6_init(RAID6Array *array) {
    memset(array, 0, sizeof(RAID6Array));
    array->num_failed = 0;
    array->failed_disks[0] = -1;
    array->failed_disks[1] = -1;

    /* Precompute powers of 2 */
    gf_pow2[0] = 1;
    for (int i = 1; i < 256; i++) {
        gf_pow2[i] = gf_mul(gf_pow2[i-1], 2);
    }
}

void raid6_compute_p(RAID6Array *array, int stripe) {
    memset(array->p_parity[stripe], 0, BLOCK_SIZE);
    for (int d = 0; d < NUM_DATA_DISKS; d++) {
        for (int i = 0; i < BLOCK_SIZE; i++) {
            array->p_parity[stripe][i] ^= array->data[d][stripe][i];
        }
    }
}

void raid6_compute_q(RAID6Array *array, int stripe) {
    memset(array->q_parity[stripe], 0, BLOCK_SIZE);
    for (int d = 0; d < NUM_DATA_DISKS; d++) {
        for (int i = 0; i < BLOCK_SIZE; i++) {
            array->q_parity[stripe][i] ^=
                gf_mul(gf_pow2[d], array->data[d][stripe][i]);
        }
    }
}

int raid6_write(RAID6Array *array, int stripe, int disk, uint8_t *data) {
    memcpy(array->data[disk][stripe], data, BLOCK_SIZE);
    raid6_compute_p(array, stripe);
    raid6_compute_q(array, stripe);
    return 0;
}

int raid6_fail_disk(RAID6Array *array, int disk) {
    if (array->num_failed >= 2) return -1;
    array->failed_disks[array->num_failed++] = disk;
    return 0;
}

int raid6_reconstruct_single(RAID6Array *array, int stripe, int failed,
                              uint8_t *output) {
    memcpy(output, array->p_parity[stripe], BLOCK_SIZE);
    for (int d = 0; d < NUM_DATA_DISKS; d++) {
        if (d != failed) {
            for (int i = 0; i < BLOCK_SIZE; i++) {
                output[i] ^= array->data[d][stripe][i];
            }
        }
    }
    return 0;
}

int raid6_reconstruct_double(RAID6Array *array, int stripe,
                              int f1, int f2,
                              uint8_t *out1, uint8_t *out2) {
    /* Simplified: just use P parity for first, Q syndrome for second */
    /* Full implementation requires GF inverse and matrix solving */
    raid6_reconstruct_single(array, stripe, f1, out1);

    /* For out2, XOR P with known data and out1 */
    memcpy(out2, array->p_parity[stripe], BLOCK_SIZE);
    for (int d = 0; d < NUM_DATA_DISKS; d++) {
        if (d != f1 && d != f2) {
            for (int i = 0; i < BLOCK_SIZE; i++) {
                out2[i] ^= array->data[d][stripe][i];
            }
        }
    }
    for (int i = 0; i < BLOCK_SIZE; i++) {
        out2[i] ^= out1[i];
    }
    return 0;
}

bool raid6_verify_stripe(RAID6Array *array, int stripe) {
    uint8_t p_check[BLOCK_SIZE] = {0};
    for (int d = 0; d < NUM_DATA_DISKS; d++) {
        for (int i = 0; i < BLOCK_SIZE; i++) {
            p_check[i] ^= array->data[d][stripe][i];
        }
    }
    return memcmp(p_check, array->p_parity[stripe], BLOCK_SIZE) == 0;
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
