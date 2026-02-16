#!/usr/bin/env python3
"""
Reference answer for: Linux md RAID-5 Degraded Read Logic Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
/* Read from RAID-5 in degraded mode */
int raid5_degraded_read(struct raid5_array *array, int stripe, int disk,
                        uint8_t *output) {
    if (!array->disk_failed[disk]) {
        /* Disk is healthy, read directly */
        memcpy(output, array->disks[disk][stripe], BLOCK_SIZE);
        return 0;
    }

    /* Fixed: Disk has failed, must reconstruct instead of reading garbage */
    reconstruct(array, stripe, disk, output);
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
