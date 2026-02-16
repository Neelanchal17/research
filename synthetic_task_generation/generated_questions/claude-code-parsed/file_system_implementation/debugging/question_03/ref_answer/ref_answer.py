#!/usr/bin/env python3
"""
Reference answer for: Incorrect Multi-Level Index Traversal
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
uint32_t get_block_ptr(struct inode *inode, uint32_t logical_block) {
    if (logical_block < DIRECT_BLOCKS) {
        return inode->direct[logical_block];
    }
    logical_block -= DIRECT_BLOCKS;

    if (logical_block < SINGLE_INDIRECT_BLOCKS) {
        uint32_t *indirect = read_block(inode->single_indirect);
        return indirect[logical_block];
    }
    logical_block -= SINGLE_INDIRECT_BLOCKS;

    /* Double indirect */
    uint32_t *dind_table = read_block(inode->double_indirect);
    uint32_t first_idx = logical_block / PTRS_PER_BLOCK;
    uint32_t second_idx = logical_block % PTRS_PER_BLOCK;  /* Fix: use modulo instead of division */
    uint32_t *ind_table = read_block(dind_table[first_idx]);
    return ind_table[second_idx];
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
