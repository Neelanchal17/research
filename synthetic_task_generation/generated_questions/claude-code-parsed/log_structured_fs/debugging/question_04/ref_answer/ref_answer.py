#!/usr/bin/env python3
"""
Reference answer for: f2fs Garbage Collector Misses Dead Blocks
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
/* Check if block is still live (referenced by current inode) */
bool is_block_live(struct gccontext *gc, int segment, int offset, struct summary_entry *entry) {
    if (entry->inode_num < 0 || entry->inode_num >= gc->imap_size)
        return false;

    int32_t current_inode_addr = gc->imap[entry->inode_num];
    if (current_inode_addr == -1) return false;  /* Inode deleted */

    /* For data blocks: check if inode still points here */
    int32_t disk_addr = segment * 8 + offset;
    int32_t expected_addr = gc->block_pointers[entry->block_offset];

    /* FIX: Block is live if current address matches (was != which is wrong) */
    return disk_addr == expected_addr;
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
