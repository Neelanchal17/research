#!/usr/bin/env python3
"""
Reference answer for: Linux md RAID-5 Write Hole Vulnerability
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
/* Write to RAID-5 - fixed with write-ahead log to prevent write hole */
int raid5_write(struct raid5_array *array, int stripe, int disk,
                uint8_t *new_data) {
    /* Read old data and old parity */
    uint8_t old_data[BLOCK_SIZE];
    uint8_t old_parity[BLOCK_SIZE];
    memcpy(old_data, array->disks[disk][stripe], BLOCK_SIZE);
    memcpy(old_parity, array->disks[array->parity_disk][stripe], BLOCK_SIZE);

    /* Compute new parity: P_new = P_old XOR D_old XOR D_new */
    uint8_t new_parity[BLOCK_SIZE];
    for (int i = 0; i < BLOCK_SIZE; i++) {
        new_parity[i] = old_parity[i] ^ old_data[i] ^ new_data[i];
    }

    /* Step 1: Write to log first (journaling) */
    array->write_log.stripe = stripe;
    array->write_log.disk = disk;
    memcpy(array->write_log.old_data, old_data, BLOCK_SIZE);
    memcpy(array->write_log.new_data, new_data, BLOCK_SIZE);
    memcpy(array->write_log.new_parity, new_parity, BLOCK_SIZE);
    array->write_log.valid = 1;
    /* sync log to disk */

    /* Step 2: Write data and parity */
    memcpy(array->disks[disk][stripe], new_data, BLOCK_SIZE);
    memcpy(array->disks[array->parity_disk][stripe], new_parity, BLOCK_SIZE);

    /* Step 3: Invalidate log */
    array->write_log.valid = 0;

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
