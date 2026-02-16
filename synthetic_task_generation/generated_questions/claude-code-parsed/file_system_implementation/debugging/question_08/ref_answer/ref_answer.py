#!/usr/bin/env python3
"""
Reference answer for: Block Bitmap Off-By-One Error
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
void bitmap_init(struct block_bitmap *bm) {
    memset(bm->bits, 0, sizeof(bm->bits));

    /* Fix: Mark reserved blocks as used */
    int i;
    for (i = 0; i < RESERVED_BLOCKS; i++) {
        int byte = i / 8;
        int bit = i % 8;
        bm->bits[byte] |= (1 << bit);
    }
    bm->free_count = TOTAL_BLOCKS - RESERVED_BLOCKS;
}

int bitmap_alloc(struct block_bitmap *bm) {
    int i;

    /* Fix: Start from RESERVED_BLOCKS */
    for (i = RESERVED_BLOCKS; i < TOTAL_BLOCKS; i++) {
        int byte = i / 8;
        int bit = i % 8;
        if (!(bm->bits[byte] & (1 << bit))) {
            bm->bits[byte] |= (1 << bit);
            bm->free_count--;
            return i;
        }
    }
    return -1;
}

void bitmap_free(struct block_bitmap *bm, int block) {
    if (block < RESERVED_BLOCKS || block >= TOTAL_BLOCKS) return;
    int byte = block / 8;
    int bit = block % 8;
    if (bm->bits[byte] & (1 << bit)) {
        bm->bits[byte] &= ~(1 << bit);
        bm->free_count++;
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
