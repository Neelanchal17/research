#!/usr/bin/env python3
"""
Reference answer for: Fletcher Checksum Overflow
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
#include <stdint.h>
#include <stddef.h>

/* Kernel compatibility types */
typedef uint8_t u8;
typedef uint16_t u16;

/* Fletcher-16 checksum with proper modulo to prevent overflow */
u16 fletcher16(const u8 *data, size_t len) {
    u16 sum1 = 0;
    u16 sum2 = 0;
    size_t i;

    for (i = 0; i < len; i++) {
        sum1 = (sum1 + data[i]) % 255;   /* Apply modulo to prevent overflow */
        sum2 = (sum2 + sum1) % 255;      /* Apply modulo to prevent overflow */
    }

    return (sum2 << 8) | sum1;
}

/* Hash combine function for Merkle tree */
u32 hash_combine_local(u32 a, u32 b) {
    return a ^ (b + 0x9e3779b9 + (a << 6) + (a >> 2));
}

/* Compute hash for leaf node data */
u32 compute_leaf_hash(const u8 *data, size_t len) {
    u32 hash = 0x811c9dc5;  /* FNV-1a offset basis */
    for (size_t i = 0; i < len; i++) {
        hash ^= data[i];
        hash *= 0x01000193;  /* FNV prime */
    }
    return hash;
}

/* Compute hash for internal node from children hashes */
void compute_internal_hash(struct merkle_node *node) {
    u32 hash = 0;
    for (int i = 0; i < MERKLE_FANOUT; i++) {
        if (node->children[i] != NULL) {
            hash = hash_combine_local(hash, node->children[i]->hash);
        }
    }
    node->hash = hash;
}

/* Verify merkle node by recomputing hash from children */
bool verify_merkle_node(struct merkle_node *node) {
    if (node->level == 0) {
        /* Leaf node - assume hash is valid */
        return true;
    }

    /* Recompute hash from children */
    u32 computed_hash = 0;
    for (int i = 0; i < MERKLE_FANOUT; i++) {
        if (node->children[i] != NULL) {
            computed_hash = hash_combine_local(computed_hash, node->children[i]->hash);
        }
    }

    return computed_hash == node->hash;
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
