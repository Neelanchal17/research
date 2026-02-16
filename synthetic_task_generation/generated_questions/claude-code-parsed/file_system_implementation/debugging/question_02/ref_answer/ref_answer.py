#!/usr/bin/env python3
"""
Reference answer for: Wrong Bitmap Update - Missing Bit Set
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
/* Allocate a new data block */
int allocate_block(struct block_bitmap *bm) {
    int i;
    for (i = 0; i < bm->total_blocks; i++) {
        int byte_idx = i / BITS_PER_BYTE;
        int bit_idx = i % BITS_PER_BYTE;

        if (!(bm->bitmap[byte_idx] & (1 << bit_idx))) {
            /* Found free block - mark it as used */
            bm->bitmap[byte_idx] |= (1 << bit_idx);
            bm->free_blocks--;
            return i;
        }
    }
    return -1;
}

/* Free a data block */
void free_block(struct block_bitmap *bm, int block_num) {
    int byte_idx = block_num / BITS_PER_BYTE;
    int bit_idx = block_num % BITS_PER_BYTE;
    bm->bitmap[byte_idx] &= ~(1 << bit_idx);
    bm->free_blocks++;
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
