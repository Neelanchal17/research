#!/usr/bin/env python3
"""
Reference answer for: Linux md RAID-5 Parity Update Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
/* Update parity when a single data block changes */
void update_parity_on_write(struct raid5_stripe *stripe,
                            int disk_num, uint8_t *new_data) {
    /* Read-Modify-Write for parity update:
     * new_parity = old_parity XOR old_data XOR new_data
     */
    xor_blocks(stripe->parity, stripe->data[disk_num], BLOCK_SIZE);

    /* Update the data block */
    memcpy(stripe->data[disk_num], new_data, BLOCK_SIZE);

    /* XOR with new data to complete parity update */
    xor_blocks(stripe->parity, new_data, BLOCK_SIZE);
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
