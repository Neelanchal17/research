#!/usr/bin/env python3
"""
Reference answer for: Block Allocation Off-by-One (Linux VFS Compatible)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
void alloc_init(block_alloc_t *a) {
    memset(a->bitmap, 0, sizeof(a->bitmap));
    a->free_count = NUM_BLOCKS;
}

int alloc_block(block_alloc_t *a) {
    for (int i = 0; i < NUM_BLOCKS; i++) {
        int byte = i / 8;
        int bit = i % 8;
        if ((a->bitmap[byte] & (1 << bit)) == 0) {
            a->bitmap[byte] |= (1 << bit);
            a->free_count--;
            return i;
        }
    }
    return -1;
}

void free_block(block_alloc_t *a, int block) {
    /* Fixed: Add bounds checking */
    if (block < 0 || block >= NUM_BLOCKS) {
        return;
    }
    int byte = block / 8;
    int bit = block % 8;
    /* Fixed: Check if block was actually allocated before freeing */
    if ((a->bitmap[byte] & (1 << bit)) != 0) {
        a->bitmap[byte] &= ~(1 << bit);
        a->free_count++;
    }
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
