#!/usr/bin/env python3
"""
Reference answer for: Interrupt Handler Race Condition
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
int submit_request(void *dev, void *req) {
    disable_interrupts();
    request_pending = 1;
    request_complete = 0;
    write_command(dev, req);
    enable_interrupts();

    while (!request_complete) {
        /* Wait for interrupt */
    }
    request_pending = 0;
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
