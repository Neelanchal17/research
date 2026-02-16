#!/usr/bin/env python3
"""
Reference answer for: Buffer Cache Double Write Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
int cache_write(int block_num, uint8_t *data) {
    int slot = -1;
    int i;

    /* Find or allocate cache entry */
    for (i = 0; i < CACHE_SIZE; i++) {
        if (cache[i].valid && cache[i].block_num == block_num) {
            slot = i;
            break;
        }
        if (!cache[i].valid && slot < 0) slot = i;
    }

    if (slot < 0) slot = 0;  /* Evict first */

    /* Fix: Flush dirty data BEFORE overwriting cache entry */
    if (cache[slot].valid && cache[slot].dirty &&
        cache[slot].block_num != block_num) {
        disk_write(cache[slot].block_num, cache[slot].data);
    }

    cache[slot].block_num = block_num;
    memcpy(cache[slot].data, data, BLOCK_SIZE);
    cache[slot].valid = true;
    cache[slot].dirty = true;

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
