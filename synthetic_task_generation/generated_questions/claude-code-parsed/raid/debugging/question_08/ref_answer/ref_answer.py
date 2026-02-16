#!/usr/bin/env python3
"""
Reference answer for: Linux md RAID-10 Mirror Failover Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
/* Select which mirror to read from in a pair */
int select_mirror(struct raid10_array *array, int pair, int block) {
    int primary = pair * 2;
    int secondary = pair * 2 + 1;

    /* Check for failures first */
    if (array->disk_failed[primary] && !array->disk_failed[secondary]) {
        return secondary;
    }
    if (array->disk_failed[secondary] && !array->disk_failed[primary]) {
        return primary;
    }
    if (array->disk_failed[primary] && array->disk_failed[secondary]) {
        return -1;  /* Both failed */
    }

    /* Load balance between healthy mirrors */
    if (array->read_count[primary] <= array->read_count[secondary]) {
        return primary;
    }
    return secondary;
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
