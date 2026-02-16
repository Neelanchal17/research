#!/usr/bin/env python3
"""
Reference answer for: Linux md RAID-1 Crash Consistency Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
int raid1_write(struct raid1_array *array, int block, uint8_t *data) {
    /* Step 1: Log the write intent with block number */
    int log_slot = array->log_head % 10;
    memcpy(array->write_intent_log[log_slot], data, BLOCK_SIZE);
    ((int*)array->write_intent_log[log_slot])[0] = block;  /* Store block# */
    array->log_head++;

    /* Step 2: Flush log to make it durable */
    /* sync(); - simulated */

    /* Step 3: Write to both mirrors */
    disk_write(array->disk0[block], data, BLOCK_SIZE);
    disk_write(array->disk1[block], data, BLOCK_SIZE);

    /* Step 4: Mark log entry as complete */
    ((int*)array->write_intent_log[log_slot])[0] = -1;  /* Invalidate */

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
