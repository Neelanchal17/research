#!/usr/bin/env python3
"""
Reference answer for: f2fs struct segment Flush Loses Last struct block
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
void seg_init(struct segment *seg) {
    seg->used_blocks = 0;
}

int seg_add_block(struct segment *seg, const uint8_t *data) {
    if (seg->used_blocks >= BLOCKS_PER_SEG) return -1;
    memcpy(seg->blocks[seg->used_blocks], data, BLOCK_SIZE);
    return seg->used_blocks++;
}

int seg_flush(struct segment *seg, uint8_t *disk, int disk_offset) {
    int blocks_written = 0;

    /* FIX: Use < used_blocks to include all blocks (was < used_blocks - 1) */
    for (int i = 0; i < seg->used_blocks; i++) {
        memcpy(disk + disk_offset + i * BLOCK_SIZE, seg->blocks[i], BLOCK_SIZE);
        blocks_written++;
    }
    seg->used_blocks = 0;
    return blocks_written;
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
