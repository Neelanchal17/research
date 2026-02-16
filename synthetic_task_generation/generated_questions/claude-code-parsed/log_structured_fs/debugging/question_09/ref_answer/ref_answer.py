#!/usr/bin/env python3
"""
Reference answer for: f2fs File Read Returns Wrong Size
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
size_t read_file(uint8_t *disk, struct inode *inode, uint8_t *buf, size_t buf_size) {
    size_t total_read = 0;

    for (int i = 0; i < inode->num_blocks; i++) {
        int32_t block_addr = inode->block_ptrs[i];
        if (total_read + BLOCK_SIZE > buf_size) break;

        memcpy(buf + total_read, disk + block_addr * BLOCK_SIZE, BLOCK_SIZE);
        total_read += BLOCK_SIZE;
    }

    /* FIX: Return actual file size, not block-aligned size */
    return (total_read < inode->size) ? total_read : inode->size;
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
