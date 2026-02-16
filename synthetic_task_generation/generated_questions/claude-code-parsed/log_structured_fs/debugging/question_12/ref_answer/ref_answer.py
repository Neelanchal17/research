#!/usr/bin/env python3
"""
Reference answer for: f2fs NAT Piece Index Calculation Error
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
int32_t get_imap_piece_addr(struct imap_info *info, int inode_num) {
    if (inode_num < 0) return -1;

    /* FIX: Use division to find which piece contains this inode (was using % modulo) */
    int piece_idx = inode_num / INODES_PER_PIECE;

    if (piece_idx >= info->num_pieces) return -1;
    return info->piece_addrs[piece_idx];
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
