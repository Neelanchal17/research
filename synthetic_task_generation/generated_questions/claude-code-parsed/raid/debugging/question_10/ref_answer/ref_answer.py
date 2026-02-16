#!/usr/bin/env python3
"""
Reference answer for: Linux md RAID Hot Spare Premature Activation Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
/* Initialize spare with data from surviving disks */
int init_spare_block(struct hot_spare *spare, int block, uint8_t *data) {
    memcpy(spare->data[block], data, BLOCK_SIZE);
    spare->blocks_initialized++;
    return 0;
}

int activate_spare(struct raid_array *array) {
    if (array->spare.state != SPARE_STANDBY) {
        return -1;
    }

    /* Fixed: First set to ACTIVATING state instead of ACTIVE */
    array->spare.state = SPARE_ACTIVATING;
    array->spare.blocks_initialized = 0;

    /* Initialize all blocks first */
    for (int b = 0; b < NUM_BLOCKS; b++) {
        uint8_t reconstructed[BLOCK_SIZE];
        /* Reconstruct block from other disks... */
        memset(reconstructed, 0, BLOCK_SIZE);
        init_spare_block(&array->spare, b, reconstructed);
    }

    /* Only set ACTIVE after all blocks initialized */
    if (array->spare.blocks_initialized == NUM_BLOCKS) {
        array->spare.state = SPARE_ACTIVE;
        return 0;
    }

    array->spare.state = SPARE_FAILED;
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
