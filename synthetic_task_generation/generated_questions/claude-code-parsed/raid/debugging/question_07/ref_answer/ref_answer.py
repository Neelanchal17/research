#!/usr/bin/env python3
"""
Reference answer for: Linux md RAID-5 XOR Reconstruction Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
/* Reconstruct a block from failed disk using XOR */
void reconstruct_block(struct raid5_array *array, int stripe,
                       uint8_t *output) {
    /* Initialize output to first surviving disk */
    int first = (array->failed_disk == 0) ? 1 : 0;
    memcpy(output, array->disks[first][stripe], BLOCK_SIZE);

    /* XOR with remaining surviving disks */
    for (int d = first + 1; d < NUM_DISKS; d++) {
        if (d == array->failed_disk) continue;
        for (int i = 0; i < BLOCK_SIZE; i++) {
            /* Fixed: Use XOR (^=) instead of assignment (=) */
            output[i] ^= array->disks[d][stripe][i];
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
