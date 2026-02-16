#!/usr/bin/env python3
"""
Reference answer for: Large File Block Group Switch Off-By-One (ext2)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
/* Check if a block is allocated in the bitmap */
bool is_block_allocated(struct block_allocator *alloc, int block) {
    if (block < 0 || block >= alloc->num_blocks) return false;
    int byte = block / 8;
    int bit = block % 8;
    return (alloc->bitmap[byte] & (1 << bit)) != 0;
}

/* Allocate a block */
int alloc_block(struct block_allocator *alloc) {
    if (alloc->free_count == 0) return -1;

    /* Start search from last allocation position for locality */
    for (int i = 0; i < alloc->num_blocks; i++) {
        int block = (alloc->last_alloc + i) % alloc->num_blocks;
        int byte = block / 8;
        int bit = block % 8;

        if (!(alloc->bitmap[byte] & (1 << bit))) {
            /* Mark as allocated */
            alloc->bitmap[byte] |= (1 << bit);
            alloc->free_count--;
            alloc->last_alloc = block + 1;
            return block;
        }
    }
    return -1;
}

/* Free a block */
void free_block(struct block_allocator *alloc, int block) {
    if (block < 0 || block >= alloc->num_blocks) return;
    int byte = block / 8;
    int bit = block % 8;

    if (alloc->bitmap[byte] & (1 << bit)) {
        alloc->bitmap[byte] &= ~(1 << bit);
        alloc->free_count++;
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
