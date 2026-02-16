#!/usr/bin/env python3
"""
Reference answer for: Reed-Solomon Erasure Coding
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
/* Compute XOR parity for Reed-Solomon (simple single parity) */
void compute_parity(struct reed_solomon *rs) {
    /* Zero out parity shard first */
    memset(rs->shards[rs->data_shards], 0, rs->shard_size);

    /* XOR all data shards to compute parity */
    for (int d = 0; d < rs->data_shards; d++) {
        for (size_t i = 0; i < rs->shard_size; i++) {
            rs->shards[rs->data_shards][i] ^= rs->shards[d][i];
        }
    }
}

/* Verify integrity by checking XOR of all shards equals zero */
bool verify_integrity(struct reed_solomon *rs) {
    u8 check[256] = {0};

    /* XOR all shards including parity - result should be zero */
    for (int s = 0; s < rs->data_shards + rs->parity_shards; s++) {
        for (size_t i = 0; i < rs->shard_size; i++) {
            check[i] ^= rs->shards[s][i];
        }
    }

    /* Check if result is all zeros */
    for (size_t i = 0; i < rs->shard_size; i++) {
        if (check[i] != 0) {
            return false;
        }
    }
    return true;
}

/* Reconstruct a missing shard using XOR */
int reconstruct_shard(struct reed_solomon *rs, int failed_shard) {
    /* Zero out the failed shard */
    memset(rs->shards[failed_shard], 0, rs->shard_size);

    /* XOR all other shards to reconstruct */
    for (int s = 0; s < rs->data_shards + rs->parity_shards; s++) {
        if (s != failed_shard) {
            for (size_t i = 0; i < rs->shard_size; i++) {
                rs->shards[failed_shard][i] ^= rs->shards[s][i];
            }
        }
    }

    return 0;
}
'''

def get_reference_answer() -> dict:
    """Return the reference answer."""
    return {
        "answer": MCQ_ANSWER,
        "code": REFERENCE_CODE
    }


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=MCQ_ANSWER, code=REFERENCE_CODE)


if __name__ == "__main__":
    ans = get_reference_answer()
    print(f"MCQ Answer: {ans['answer']}")
    print(f"Reference Code:\n{ans['code']}")
