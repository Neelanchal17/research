#!/usr/bin/env python3
"""
Reference answer for: Off-by-One Inode Calculation Error
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
/* Get the disk block containing a given inode */
int inode_to_block(int inode_num) {
    return INODE_START_BLOCK + ((inode_num - 1) / INODES_PER_BLOCK);
}

/* Get offset within block for a given inode */
int inode_offset(int inode_num) {
    return (inode_num - 1) % INODES_PER_BLOCK;
}

/* Read inode from disk - inode numbers start at 1 */
struct inode* read_inode(int inode_num) {
    int block = inode_to_block(inode_num);
    int offset = inode_offset(inode_num);

    char* block_data = read_block(block);
    return (struct inode*)(block_data + offset * sizeof(struct inode));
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
