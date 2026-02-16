#!/usr/bin/env python3
"""
Reference answer for: Missing Memory Barrier
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
void submit_io_request(struct device *dev, struct request *req) {
    dev->request_buffer[0] = req->command;
    dev->request_buffer[1] = req->lba;
    dev->request_buffer[2] = req->length;

    /* Write memory barrier ensures all writes complete before doorbell */
    __sync_synchronize();  /* Or wmb() / asm volatile("" ::: "memory") */

    dev->doorbell = 1;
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
