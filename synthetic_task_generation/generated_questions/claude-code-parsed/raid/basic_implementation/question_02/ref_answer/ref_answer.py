#!/usr/bin/env python3
"""
Reference answer for: XOR Parity Computation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void xor_parity_init(XORParity *xp, size_t block_size) {
    xp->block_size = block_size;
}

void xor_compute_parity(XORParity *xp, uint8_t **blocks, int num_blocks,
                        uint8_t *parity_out) {
    memset(parity_out, 0, xp->block_size);
    for (int b = 0; b < num_blocks; b++) {
        for (size_t i = 0; i < xp->block_size; i++) {
            parity_out[i] ^= blocks[b][i];
        }
    }
}

void xor_reconstruct_block(XORParity *xp, uint8_t *parity,
                           uint8_t **remaining_blocks, int num_remaining,
                           uint8_t *reconstructed_out) {
    memcpy(reconstructed_out, parity, xp->block_size);
    for (int b = 0; b < num_remaining; b++) {
        for (size_t i = 0; i < xp->block_size; i++) {
            reconstructed_out[i] ^= remaining_blocks[b][i];
        }
    }
}

bool xor_verify_stripe(XORParity *xp, uint8_t **blocks, int num_blocks,
                       uint8_t *parity) {
    uint8_t computed[xp->block_size];
    xor_compute_parity(xp, blocks, num_blocks, computed);
    return memcmp(computed, parity, xp->block_size) == 0;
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
