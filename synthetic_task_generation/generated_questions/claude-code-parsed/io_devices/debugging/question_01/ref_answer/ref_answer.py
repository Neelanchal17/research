#!/usr/bin/env python3
"""
Reference answer for: Polling Loop Never Exits
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
int poll_device_status(struct device *dev, int max_polls) {
    int polls = 0;
    while (polls < max_polls) {
        uint32_t status = read_status(dev);
        if (status == STATUS_READY) {
            return 0;  /* Success */
        }
        if (status == STATUS_ERROR) {
            return -1; /* Error */
        }
        polls++;
    }
    return -2;  /* Timeout */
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
