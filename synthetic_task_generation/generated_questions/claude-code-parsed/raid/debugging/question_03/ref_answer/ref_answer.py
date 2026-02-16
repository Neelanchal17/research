#!/usr/bin/env python3
"""
Reference answer for: Linux md RAID-1 Rebuild Loop Boundary Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
/* Rebuild failed disk from surviving mirror */
int rebuild_disk(struct raid1_array *array, int failed_disk) {
    int source_disk = (failed_disk == 0) ? 1 : 0;
    int blocks_rebuilt = 0;

    /* Fixed: Loop starts from 0 to include first block */
    for (int block = 0; block < NUM_BLOCKS; block++) {
        if (!array->block_valid[source_disk][block]) {
            continue;  /* Source block not valid, skip */
        }

        if (failed_disk == 0) {
            memcpy(array->disk0[block], array->disk1[block], BLOCK_SIZE);
            array->block_valid[0][block] = true;
        } else {
            memcpy(array->disk1[block], array->disk0[block], BLOCK_SIZE);
            array->block_valid[1][block] = true;
        }
        blocks_rebuilt++;
    }

    return blocks_rebuilt;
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
