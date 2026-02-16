#!/usr/bin/env python3
"""
Reference answer for: Linux md RAID-0 Disk Offset Calculation Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
/* Read data spanning multiple stripes */
int raid0_read(struct raid0_array *array, uint64_t offset,
               uint8_t *buffer, uint32_t length) {
    uint32_t bytes_read = 0;

    while (bytes_read < length) {
        /* Calculate which stripe and position within stripe */
        uint64_t logical_pos = offset + bytes_read;
        uint64_t stripe_num = logical_pos / STRIPE_SIZE;
        uint64_t stripe_offset = logical_pos % STRIPE_SIZE;

        /* Calculate disk and block within disk */
        int disk = stripe_num % NUM_DISKS;
        uint64_t disk_block = stripe_num / NUM_DISKS;
        uint32_t bytes_in_stripe = STRIPE_SIZE - stripe_offset;
        uint32_t to_read = length - bytes_read;
        if (to_read > bytes_in_stripe) {
            to_read = bytes_in_stripe;
        }
        /* Fixed: Removed the erroneous + 1 from disk offset calculation */
        uint64_t disk_offset = disk_block * STRIPE_SIZE + stripe_offset;

        memcpy(buffer + bytes_read,
               array->disks[disk] + disk_offset,
               to_read);

        bytes_read += to_read;
    }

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
