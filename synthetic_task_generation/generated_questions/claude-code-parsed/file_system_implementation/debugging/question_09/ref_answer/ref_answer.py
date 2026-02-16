#!/usr/bin/env python3
"""
Reference answer for: Indirect Block Pointer Overflow
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
int get_physical_block(struct inode *inode, int logical_block) {
    if (logical_block < 0) return -1;

    /* Direct blocks */
    if (logical_block < DIRECT_BLOCKS) {
        return inode->direct[logical_block];
    }

    /* Indirect block - Fix: subtract DIRECT_BLOCKS */
    int indirect_index = logical_block - DIRECT_BLOCKS;
    if (indirect_index < PTRS_PER_BLOCK) {
        int indirect_blk = inode->indirect;
        return indirect_blocks[indirect_blk][indirect_index];
    }

    return -1;  /* Beyond max file size */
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
