#!/usr/bin/env python3
"""
Reference answer for: Over-Provisioning Calculation Bug
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
void op_init(struct opmanager *mgr, int total_blocks, double op_percent) {
    mgr->total_blocks = total_blocks;
    // FIX: OP percentage is extra space above user capacity
    // user_blocks = total / (1 + op_percent)
    mgr->user_blocks = (int)(total_blocks / (1.0 + op_percent));
    mgr->reserved_blocks = total_blocks - mgr->user_blocks;
}

double get_op_ratio(struct opmanager *mgr) {
    return (double)mgr->reserved_blocks / mgr->user_blocks;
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
