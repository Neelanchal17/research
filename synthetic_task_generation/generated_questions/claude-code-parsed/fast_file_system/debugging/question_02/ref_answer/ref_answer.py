#!/usr/bin/env python3
"""
Reference answer for: Fragment Allocation Overlap Bug (ext2)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
/* Block mapping function for inode */
uint32_t bmap(struct inode *inode, uint32_t block_num) {
    /* Direct blocks */
    if (block_num < DIRECT_BLOCKS) {
        return inode->direct[block_num];
    }

    /* Indirect blocks */
    block_num -= DIRECT_BLOCKS;
    if (block_num < INDIRECT_BLOCKS) {
        /* Return the mapping from indirect block */
        return indirect_block[block_num];
    }

    /* Double indirect would go here */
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
