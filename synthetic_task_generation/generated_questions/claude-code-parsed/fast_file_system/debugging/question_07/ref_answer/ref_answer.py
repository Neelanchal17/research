#!/usr/bin/env python3
"""
Reference answer for: Superblock Checksum Calculation Error (ext2)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
static uint32_t next_block = 1;
static uint16_t next_offset = 0;

/* Allocate a fragment */
struct fragment *frag_alloc(struct fragment_allocator *alloc, uint16_t size) {
    if (alloc->count >= MAX_FRAGMENTS) return NULL;

    /* Try to find space in existing block */
    if (next_offset + size <= alloc->block_size) {
        struct fragment *frag = &alloc->fragments[alloc->count];
        frag->block = next_block;
        frag->offset = next_offset;
        frag->size = size;
        next_offset += size;
        alloc->count++;
        return frag;
    }

    /* Need new block */
    next_block++;
    next_offset = 0;

    struct fragment *frag = &alloc->fragments[alloc->count];
    frag->block = next_block;
    frag->offset = 0;
    frag->size = size;
    next_offset = size;
    alloc->count++;
    return frag;
}

/* Free a fragment */
void frag_free(struct fragment_allocator *alloc, struct fragment *frag) {
    /* Find and remove fragment */
    for (int i = 0; i < alloc->count; i++) {
        if (&alloc->fragments[i] == frag) {
            /* Mark as free by setting size to 0 */
            frag->size = 0;
            return;
        }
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
