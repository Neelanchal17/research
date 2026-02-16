#!/usr/bin/env python3
"""
Reference answer for: Block Group Global Address Wrong (ext2)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
/* Reserve preallocated space */
int prealloc_reserve(struct prealloc_pool *pool, uint64_t start, uint32_t length) {
    if (pool->count >= pool->capacity) return -1;

    struct prealloc *pa = &pool->entries[pool->count];
    pa->start = start;
    pa->length = length;
    pa->used = 0;

    pool->count++;
    return 0;
}

/* Get a block from preallocation */
uint64_t prealloc_get_block(struct prealloc_pool *pool, uint64_t hint_start) {
    for (int i = 0; i < pool->count; i++) {
        struct prealloc *pa = &pool->entries[i];
        if (pa->start == hint_start && pa->used < pa->length) {
            uint64_t block = pa->start + pa->used;
            pa->used++;
            return block;
        }
    }
    return -1;
}

/* Release unused preallocation */
int prealloc_release(struct prealloc_pool *pool, uint64_t start) {
    for (int i = 0; i < pool->count; i++) {
        struct prealloc *pa = &pool->entries[i];
        if (pa->start == start) {
            /* Truncate to just what was used */
            pa->length = pa->used;
            return 0;
        }
    }
    return -1;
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
