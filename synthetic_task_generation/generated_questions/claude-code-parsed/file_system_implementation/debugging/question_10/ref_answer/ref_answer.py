#!/usr/bin/env python3
"""
Reference answer for: Truncate Doesn't Free Blocks
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
int file_truncate(struct file *f, uint32_t new_size) {
    uint32_t old_size = f->size;

    if (new_size >= old_size) {
        /* Extending or same size - just update size */
        f->size = new_size;
        return 0;
    }

    /* Calculate new block count */
    int new_block_count = (new_size + BLOCK_SIZE - 1) / BLOCK_SIZE;
    if (new_size == 0) new_block_count = 0;

    /* Fix: Free blocks that are no longer needed */
    for (int i = new_block_count; i < f->block_count; i++) {
        block_free(f->blocks[i]);
    }

    f->size = new_size;
    f->block_count = new_block_count;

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
